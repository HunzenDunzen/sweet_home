import com.eteks.sweethome3d.SweetHome3D;
import com.eteks.sweethome3d.j3d.PhotoRenderer;
import com.eteks.sweethome3d.model.*;
import java.awt.image.BufferedImage;
import java.awt.image.ImageObserver;
import java.io.*;
import java.lang.foreign.*;
import java.lang.invoke.MethodHandle;
import java.lang.reflect.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.imageio.ImageIO;

/**
 * High-throughput 16-core raytraced walkthrough frame worker for smartphone (9:16) apartment tours.
 *
 * Optimizations over naive per-frame PhotoRenderer.render():
 *   1. Full 16/16 logical CPU utilization on Intel hybrid CPUs (6P + 8E + 2 LP-E cores) via Win32 High-QoS
 *      (EcoQoS OFF at NORMAL_PRIORITY_CLASS) + protected-TID LP-E bucket-thread unparker.
 *   2. Direct SunflowAPI render dispatch after a 1x1 camera sync so PhotoRenderer does not overwrite
 *      video ray-depth / AA options (`aa.min=-1, aa.max=0`, `depths.diffuse=0, reflection=1, refraction=2`).
 *   3. Per-frame 8.0 m spatial light culling in LightServer (`<= 800 cm` horizontal radius around camera),
 *      eliminating redundant shadow rays through distant closed rooms while keeping 100% of current + adjacent
 *      room lighting and clean `numSkySamples=10` sky illumination (zero solar-disc fireflies).
 */
public class Sh3dWalkthroughRenderer {
    private static volatile boolean WIN32_QOS_INITIALIZED = false;
    private static volatile MethodHandle MH_SET_THREAD_AFFINITY;
    private static final double LIGHT_CULL_RADIUS_CM = 800.0;

    private static synchronized void initWin32HighQos() {
        if (WIN32_QOS_INITIALIZED) return;
        WIN32_QOS_INITIALIZED = true;
        if (!System.getProperty("os.name", "").toLowerCase().contains("win")) return;
        try {
            Linker linker = Linker.nativeLinker();
            SymbolLookup k32 = SymbolLookup.libraryLookup("kernel32", Arena.global());
            MethodHandle getCurProc = linker.downcallHandle(
                k32.find("GetCurrentProcess").orElseThrow(),
                FunctionDescriptor.of(ValueLayout.ADDRESS)
            );
            MethodHandle setProcInfo = linker.downcallHandle(
                k32.find("SetProcessInformation").orElseThrow(),
                FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.JAVA_INT)
            );
            MH_SET_THREAD_AFFINITY = linker.downcallHandle(
                k32.find("SetThreadAffinityMask").orElseThrow(),
                FunctionDescriptor.of(ValueLayout.JAVA_LONG, ValueLayout.ADDRESS, ValueLayout.JAVA_LONG)
            );
            MemorySegment hProc = (MemorySegment) getCurProc.invokeExact();
            try (Arena arena = Arena.ofConfined()) {
                MemorySegment state = arena.allocate(12, 4);
                state.set(ValueLayout.JAVA_INT, 0, 1);
                state.set(ValueLayout.JAVA_INT, 4, 1);
                state.set(ValueLayout.JAVA_INT, 8, 0); // Disable EcoQoS power throttling, keep NORMAL_PRIORITY_CLASS
                int _ok = (int) setProcInfo.invokeExact(hProc, 4, state, 12);
            }
            startLpECoreUnparker();
        } catch (Throwable ignored) {
        }
    }

    private static void startLpECoreUnparker() {
        final int nCpu = Runtime.getRuntime().availableProcessors();
        if (nCpu < 16 || MH_SET_THREAD_AFFINITY == null) return;
        final int workerIdx = Integer.getInteger("sunflow.workerIndex", 0);
        final int workerCnt = Integer.getInteger("sunflow.workerCount", 1);
        final int targetPinCount = (workerCnt <= 1) ? 2 : 1;

        Thread pinner = new Thread(() -> {
            try {
                Linker linker = Linker.nativeLinker();
                SymbolLookup k32 = SymbolLookup.libraryLookup("kernel32", Arena.global());
                MethodHandle getPid = linker.downcallHandle(k32.find("GetCurrentProcessId").orElseThrow(), FunctionDescriptor.of(ValueLayout.JAVA_INT));
                MethodHandle createSnap = linker.downcallHandle(k32.find("CreateToolhelp32Snapshot").orElseThrow(), FunctionDescriptor.of(ValueLayout.ADDRESS, ValueLayout.JAVA_INT, ValueLayout.JAVA_INT));
                MethodHandle thread32First = linker.downcallHandle(k32.find("Thread32First").orElseThrow(), FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.ADDRESS));
                MethodHandle thread32Next = linker.downcallHandle(k32.find("Thread32Next").orElseThrow(), FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.ADDRESS));
                MethodHandle openThread = linker.downcallHandle(k32.find("OpenThread").orElseThrow(), FunctionDescriptor.of(ValueLayout.ADDRESS, ValueLayout.JAVA_INT, ValueLayout.JAVA_INT, ValueLayout.JAVA_INT));
                MethodHandle getExitCode = linker.downcallHandle(k32.find("GetExitCodeThread").orElseThrow(), FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.ADDRESS));
                MethodHandle getThreadTimes = linker.downcallHandle(k32.find("GetThreadTimes").orElseThrow(), FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.ADDRESS, ValueLayout.ADDRESS, ValueLayout.ADDRESS, ValueLayout.ADDRESS));
                MethodHandle closeHandle = linker.downcallHandle(k32.find("CloseHandle").orElseThrow(), FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS));

                int myPid = (int) getPid.invokeExact();
                Set<Integer> protectedTids = new HashSet<>();
                try (Arena initArena = Arena.ofConfined()) {
                    MemorySegment snap0 = (MemorySegment) createSnap.invokeExact(0x00000004, 0);
                    MemorySegment te0 = initArena.allocate(28, 4);
                    te0.set(ValueLayout.JAVA_INT, 0, 28);
                    if ((int) thread32First.invokeExact(snap0, te0) != 0) {
                        do {
                            if (te0.get(ValueLayout.JAVA_INT, 12) == myPid) {
                                protectedTids.add(te0.get(ValueLayout.JAVA_INT, 8));
                            }
                        } while ((int) thread32Next.invokeExact(snap0, te0) != 0);
                    }
                    int _c0 = (int) closeHandle.invokeExact(snap0);
                }
                Map<Integer, Long> pinnedTids = new HashMap<>();

                while (!Thread.currentThread().isInterrupted()) {
                    Thread.sleep(75);
                    ThreadGroup root = Thread.currentThread().getThreadGroup();
                    while (root.getParent() != null) root = root.getParent();
                    Thread[] all = new Thread[root.activeCount() + 32];
                    int cnt = root.enumerate(all, true);
                    int bucketCnt = 0;
                    for (int i = 0; i < cnt; i++) {
                        if (all[i] != null && all[i].getClass().getName().contains("BucketRenderer")) {
                            bucketCnt++;
                            if (all[i].getPriority() < Thread.NORM_PRIORITY) {
                                all[i].setPriority(Thread.NORM_PRIORITY);
                            }
                        }
                    }
                    if (bucketCnt < 3) {
                        try (Arena snapArena = Arena.ofConfined()) {
                            MemorySegment snapP = (MemorySegment) createSnap.invokeExact(0x00000004, 0);
                            MemorySegment teP = snapArena.allocate(28, 4);
                            teP.set(ValueLayout.JAVA_INT, 0, 28);
                            if ((int) thread32First.invokeExact(snapP, teP) != 0) {
                                do {
                                    if (teP.get(ValueLayout.JAVA_INT, 12) == myPid) {
                                        protectedTids.add(teP.get(ValueLayout.JAVA_INT, 8));
                                    }
                                } while ((int) thread32Next.invokeExact(snapP, teP) != 0);
                            }
                            int _cp = (int) closeHandle.invokeExact(snapP);
                        }
                        pinnedTids.clear();
                        continue;
                    }
                    try (Arena arena = Arena.ofConfined()) {
                        MemorySegment codeOut = arena.allocate(4, 4);
                        Iterator<Map.Entry<Integer, Long>> it = pinnedTids.entrySet().iterator();
                        while (it.hasNext()) {
                            int tid = it.next().getKey();
                            MemorySegment ht = (MemorySegment) openThread.invokeExact(0x0040, 0, tid);
                            boolean alive = false;
                            if (ht.address() != 0) {
                                if ((int) getExitCode.invokeExact(ht, codeOut) != 0 && codeOut.get(ValueLayout.JAVA_INT, 0) == 259) alive = true;
                                int _c = (int) closeHandle.invokeExact(ht);
                            }
                            if (!alive) it.remove();
                        }
                        if (pinnedTids.size() >= targetPinCount) continue;

                        MemorySegment snap = (MemorySegment) createSnap.invokeExact(0x00000004, 0);
                        MemorySegment te = arena.allocate(28, 4);
                        te.set(ValueLayout.JAVA_INT, 0, 28);
                        List<Integer> myTids = new ArrayList<>();
                        if ((int) thread32First.invokeExact(snap, te) != 0) {
                            do {
                                if (te.get(ValueLayout.JAVA_INT, 12) == myPid) {
                                    int candTid = te.get(ValueLayout.JAVA_INT, 8);
                                    if (!protectedTids.contains(candTid)) myTids.add(candTid);
                                }
                            } while ((int) thread32Next.invokeExact(snap, te) != 0);
                        }
                        int _cs = (int) closeHandle.invokeExact(snap);

                        MemorySegment ft0 = arena.allocate(8, 4);
                        MemorySegment ft1 = arena.allocate(8, 4);
                        MemorySegment ft2 = arena.allocate(8, 4);
                        MemorySegment ftUser = arena.allocate(8, 4);
                        Map<Integer, Long> u0 = new HashMap<>();
                        for (int tid : myTids) {
                            if (pinnedTids.containsKey(tid)) continue;
                            MemorySegment ht = (MemorySegment) openThread.invokeExact(0x0060, 0, tid);
                            if (ht.address() != 0) {
                                if ((int) getThreadTimes.invokeExact(ht, ft0, ft1, ft2, ftUser) != 0) u0.put(tid, ftUser.get(ValueLayout.JAVA_LONG, 0));
                                int _c = (int) closeHandle.invokeExact(ht);
                            }
                        }
                        Thread.sleep(30);
                        List<Integer> busyTids = new ArrayList<>();
                        for (int tid : myTids) {
                            if (!u0.containsKey(tid)) continue;
                            MemorySegment ht = (MemorySegment) openThread.invokeExact(0x0060, 0, tid);
                            if (ht.address() != 0) {
                                if ((int) getThreadTimes.invokeExact(ht, ft0, ft1, ft2, ftUser) != 0) {
                                    if (ftUser.get(ValueLayout.JAVA_LONG, 0) - u0.get(tid) > 75000L) busyTids.add(tid);
                                }
                                int _c = (int) closeHandle.invokeExact(ht);
                            }
                        }
                        int minBusy = (workerCnt <= 1) ? 6 : 3;
                        if (busyTids.size() >= minBusy) {
                            long[] masks = (workerCnt <= 1)
                                ? new long[]{1L << (nCpu - 2), 1L << (nCpu - 1)}
                                : new long[]{1L << (nCpu - 2 + Math.floorMod(workerIdx, 2))};
                            for (int k = 0; k < busyTids.size() && pinnedTids.size() < targetPinCount; k++) {
                                int tid = busyTids.get(busyTids.size() - 1 - k);
                                long mask = masks[Math.min(pinnedTids.size(), masks.length - 1)];
                                MemorySegment ht = (MemorySegment) openThread.invokeExact(0x0060, 0, tid);
                                if (ht.address() != 0) {
                                    long prev = (long) MH_SET_THREAD_AFFINITY.invokeExact(ht, mask);
                                    int _c = (int) closeHandle.invokeExact(ht);
                                    if (prev != 0) pinnedTids.put(tid, mask);
                                }
                            }
                        }
                    }
                }
            } catch (InterruptedException ignored) {
            } catch (Throwable ignored) {
            }
        }, "sh3d-walkthrough-lpe-unparker");
        pinner.setDaemon(true);
        pinner.start();
    }

    private static float[] getLightCenterSunflow(Object lt) {
        Class<?> lc = lt.getClass();
        while (lc != null && lc != Object.class) {
            for (Field f : lc.getDeclaredFields()) {
                if (f.getName().equals("center")) {
                    try {
                        f.setAccessible(true);
                        Object pt = f.get(lt);
                        if (pt != null) {
                            float px = pt.getClass().getField("x").getFloat(pt);
                            float py = pt.getClass().getField("y").getFloat(pt);
                            float pz = pt.getClass().getField("z").getFloat(pt);
                            return new float[]{px, py, pz};
                        }
                    } catch (Exception ignored) {
                    }
                }
            }
            lc = lc.getSuperclass();
        }
        return null;
    }

    public static void main(String[] args) {
        int exitCode = 0;
        PhotoRenderer renderer = null;
        try {
            if (args.length < 5) {
                System.err.println("Usage: Sh3dWalkthroughRenderer <sh3dPath> <framesSpecFile> <width> <height> <maxLightSamples>");
                System.exit(2);
            }
            initWin32HighQos();

            String sh3dPath = args[0];
            Path specFile = Paths.get(args[1]);
            int width = Integer.parseInt(args[2]);
            int height = Integer.parseInt(args[3]);
            int maxIndoorSamples = Math.max(1, Integer.parseInt(args[4]));
            int workerIdx = Integer.getInteger("sunflow.workerIndex", 0);
            int nCpu = Runtime.getRuntime().availableProcessors();
            int desiredThreads = Integer.getInteger("sunflow.threads", nCpu + 2);

            List<String> lines = Files.readAllLines(specFile, StandardCharsets.UTF_8);
            List<String[]> tasks = new ArrayList<>();
            for (String raw : lines) {
                String s = raw.trim();
                if (s.isEmpty() || s.startsWith("#")) continue;
                tasks.add(s.split("\\|"));
            }
            int totalFrames = tasks.size();

            Constructor<SweetHome3D> ctor = SweetHome3D.class.getDeclaredConstructor();
            ctor.setAccessible(true);
            SweetHome3D app = ctor.newInstance();
            Home home = app.getHomeRecorder().readHome(sh3dPath);

            renderer = new PhotoRenderer(home, PhotoRenderer.Quality.LOW);
            BufferedImage tiny = new BufferedImage(1, 1, BufferedImage.TYPE_INT_RGB);
            renderer.render(tiny, home.getObserverCamera(), null);

            Field sfField = PhotoRenderer.class.getDeclaredField("sunflow");
            sfField.setAccessible(true);
            Object sf = sfField.get(renderer);
            Class<?> sfClass = sf.getClass();
            Method paramBool = sfClass.getMethod("parameter", String.class, boolean.class);
            Method paramInt = sfClass.getMethod("parameter", String.class, int.class);
            Method paramFloat = sfClass.getMethod("parameter", String.class, float.class);
            Method paramStr = sfClass.getMethod("parameter", String.class, String.class);
            Method applyOpts = sfClass.getMethod("options", String.class);
            Method updateCamera = sfClass.getMethod("camera", String.class, String.class);

            Field sceneF = sfClass.getDeclaredField("scene");
            sceneF.setAccessible(true);
            Object scene = sceneF.get(sf);
            Field lsF = scene.getClass().getDeclaredField("lightServer");
            lsF.setAccessible(true);
            Object lightServer = lsF.get(scene);
            Field lightsF = lightServer.getClass().getDeclaredField("lights");
            lightsF.setAccessible(true);

            Class<?> dispCls = null;
            for (Class<?> ic : PhotoRenderer.class.getDeclaredClasses()) {
                if (ic.getSimpleName().equals("BufferedImageDisplay")) {
                    dispCls = ic;
                    break;
                }
            }
            Constructor<?> dispCtor = dispCls.getDeclaredConstructor(BufferedImage.class, ImageObserver.class);
            dispCtor.setAccessible(true);
            Method sfRender = null;
            for (Method m : sfClass.getMethods()) {
                if (m.getName().equals("render") && m.getParameterCount() == 2) {
                    sfRender = m;
                    break;
                }
            }

            BufferedImage frameBuf = new BufferedImage(width, height, BufferedImage.TYPE_INT_RGB);
            final float aspect = (float) width / (float) height;
            final double r2Max = LIGHT_CULL_RADIUS_CM * LIGHT_CULL_RADIUS_CM;

            for (String[] t : tasks) {
                int frameIdx = Integer.parseInt(t[0]);
                File outFile = new File(t[1]);
                if (outFile.exists() && outFile.length() > 256) {
                    continue;
                }
                File parent = outFile.getParentFile();
                if (parent != null && !parent.exists()) {
                    parent.mkdirs();
                }
                File lockFile = new File(outFile.getPath() + ".lock");
                boolean claimed = false;
                try {
                    claimed = lockFile.createNewFile();
                } catch (IOException ignored) {
                }
                if (!claimed) {
                    continue;
                }
                try {
                    if (outFile.exists() && outFile.length() > 256) {
                        continue;
                    }
                    float x = Float.parseFloat(t[2]);
                    float y = Float.parseFloat(t[3]);
                    float z = Float.parseFloat(t[4]);
                    double yawDeg = Double.parseDouble(t[5]);
                    double pitchDeg = Double.parseDouble(t[6]);
                    double fovDeg = Double.parseDouble(t[7]);

                    ObserverCamera cam = new ObserverCamera(
                        x,
                        y,
                        z,
                        (float) Math.toRadians(yawDeg),
                        (float) Math.toRadians(pitchDeg),
                        (float) Math.toRadians(fovDeg)
                    );
                    long t0 = System.currentTimeMillis();

                    // 1x1 sync updates PhotoRenderer's exact Sunflow camera transform & sky state (~2 ms)
                    renderer.render(tiny, cam, null);
                    paramFloat.invoke(sf, "aspect", aspect);
                    updateCamera.invoke(sf, "camera", null);

                    // Spatial light culling (<= 800 cm around camera) + sample clamping (indoor=1, sky=10 for zero fireflies)
                    Object[] fullLights = (Object[]) lightsF.get(lightServer);
                    List<Object> active = new ArrayList<>(fullLights.length);
                    for (Object lt : fullLights) {
                        if (lt == null) continue;
                        Class<?> lc = lt.getClass();
                        while (lc != null && lc != Object.class) {
                            for (Field f : lc.getDeclaredFields()) {
                                if (f.getType() == int.class && !Modifier.isStatic(f.getModifiers())) {
                                    String fn = f.getName().toLowerCase(Locale.ROOT);
                                    if (fn.contains("sample")) {
                                        f.setAccessible(true);
                                        int cap = fn.contains("sky") ? 10 : maxIndoorSamples;
                                        if (f.getInt(lt) > cap) {
                                            f.setInt(lt, cap);
                                        }
                                    }
                                }
                            }
                            lc = lc.getSuperclass();
                        }
                        float[] c = getLightCenterSunflow(lt);
                        if (c == null) {
                            active.add(lt); // Keep SunSkyLight
                        } else {
                            double dx = c[0] - x;
                            double dy = c[2] - y;
                            if (dx * dx + dy * dy <= r2Max) {
                                active.add(lt);
                            }
                        }
                    }
                    Object culledArr = Array.newInstance(lightsF.getType().getComponentType(), active.size());
                    for (int k = 0; k < active.size(); k++) {
                        Array.set(culledArr, k, active.get(k));
                    }
                    lightsF.set(lightServer, culledArr);

                    try {
                        paramInt.invoke(sf, "resolutionX", width);
                        paramInt.invoke(sf, "resolutionY", height);
                        paramInt.invoke(sf, "aa.min", -1);
                        paramInt.invoke(sf, "aa.max", 0);
                        paramStr.invoke(sf, "filter", "triangle");
                        paramInt.invoke(sf, "depths.diffuse", 0);
                        paramInt.invoke(sf, "depths.reflection", 1);
                        paramInt.invoke(sf, "depths.refraction", 2);
                        paramBool.invoke(sf, "threads.lowPriority", false);
                        paramInt.invoke(sf, "threads", desiredThreads);
                        applyOpts.invoke(sf, "::options");

                        sfRender.invoke(sf, "::options", dispCtor.newInstance(frameBuf, null));
                    } finally {
                        lightsF.set(lightServer, fullLights);
                    }

                    File tmpFile = new File(outFile.getPath() + ".w" + workerIdx + ".tmp");
                    ImageIO.write(frameBuf, "png", tmpFile);
                    Files.move(tmpFile.toPath(), outFile.toPath(), StandardCopyOption.REPLACE_EXISTING);
                    long dt = System.currentTimeMillis() - t0;
                    System.out.println(String.format(Locale.US, "[W%d] Frame %04d/%04d (%d/%d lights) rendered in %d ms -> %s",
                        workerIdx, frameIdx + 1, totalFrames, active.size(), fullLights.length, dt, outFile.getName()));
                } finally {
                    lockFile.delete();
                }
            }
        } catch (Throwable t) {
            t.printStackTrace();
            exitCode = 1;
        } finally {
            if (renderer != null) {
                try {
                    renderer.dispose();
                } catch (Throwable ignored) {
                }
            }
            System.out.flush();
            System.exit(exitCode);
        }
    }
}
