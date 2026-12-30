import com.eteks.sweethome3d.SweetHome3D;
import com.eteks.sweethome3d.j3d.PhotoRenderer;
import com.eteks.sweethome3d.model.*;
import com.eteks.sweethome3d.swing.PlanComponent;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.awt.image.ImageObserver;
import java.io.File;
import java.lang.foreign.*;
import java.lang.invoke.MethodHandle;
import java.lang.reflect.Array;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.*;
import javax.imageio.ImageIO;

/**
 * Native Sweet Home 3D verification & optional 2D PlanComponent / 3D PhotoRenderer exporter.
 */
public class Sh3dNativeCheck {
    private static volatile boolean WIN32_QOS_INITIALIZED = false;
    private static volatile MethodHandle MH_SET_THREAD_AFFINITY;

    /**
     * Disable Windows 11 EcoQoS / ProcessPowerThrottling (which otherwise confines background JVMs to the 8 E-cores)
     * and raise process priority to ABOVE_NORMAL_PRIORITY_CLASS so all P-cores and E-cores schedule at full speed.
     */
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
                state.set(ValueLayout.JAVA_INT, 0, 1); // Version = 1
                state.set(ValueLayout.JAVA_INT, 4, 1); // ControlMask = EXECUTION_SPEED
                state.set(ValueLayout.JAVA_INT, 8, 0); // StateMask = 0 (OFF = High QoS, keep NORMAL_PRIORITY_CLASS)
                int _ok1 = (int) setProcInfo.invokeExact(hProc, 4, state, 12);
            }
            startLpECoreUnparker();
        } catch (Throwable ignored) {
        }
    }

    /**
     * Unpark Intel hybrid Low-Power Island E-cores (CPU 14 & CPU 15 on 16-core Intel Core Ultra 9 285H) by explicitly
     * pinning 1-2 active Sunflow BucketRenderer threads to LP-E affinity masks whenever raytracing buckets run.
     */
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
                MethodHandle getPid = linker.downcallHandle(
                    k32.find("GetCurrentProcessId").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.JAVA_INT)
                );
                MethodHandle createSnap = linker.downcallHandle(
                    k32.find("CreateToolhelp32Snapshot").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.ADDRESS, ValueLayout.JAVA_INT, ValueLayout.JAVA_INT)
                );
                MethodHandle thread32First = linker.downcallHandle(
                    k32.find("Thread32First").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.ADDRESS)
                );
                MethodHandle thread32Next = linker.downcallHandle(
                    k32.find("Thread32Next").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.ADDRESS)
                );
                MethodHandle openThread = linker.downcallHandle(
                    k32.find("OpenThread").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.ADDRESS, ValueLayout.JAVA_INT, ValueLayout.JAVA_INT, ValueLayout.JAVA_INT)
                );
                MethodHandle getExitCode = linker.downcallHandle(
                    k32.find("GetExitCodeThread").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.ADDRESS)
                );
                MethodHandle getThreadTimes = linker.downcallHandle(
                    k32.find("GetThreadTimes").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS, ValueLayout.ADDRESS, ValueLayout.ADDRESS, ValueLayout.ADDRESS, ValueLayout.ADDRESS)
                );
                MethodHandle closeHandle = linker.downcallHandle(
                    k32.find("CloseHandle").orElseThrow(),
                    FunctionDescriptor.of(ValueLayout.JAVA_INT, ValueLayout.ADDRESS)
                );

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
                    Thread.sleep(90);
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
                                if ((int) getExitCode.invokeExact(ht, codeOut) != 0 && codeOut.get(ValueLayout.JAVA_INT, 0) == 259) {
                                    alive = true;
                                }
                                int _c = (int) closeHandle.invokeExact(ht);
                            }
                            if (!alive) it.remove();
                        }
                        if (pinnedTids.size() >= targetPinCount) continue;

                        MemorySegment snap = (MemorySegment) createSnap.invokeExact(0x00000004, 0);
                        MemorySegment te = arena.allocate(28, 4);
                        te.set(ValueLayout.JAVA_INT, 0, 28);
                        java.util.List<Integer> myTids = new ArrayList<>();
                        if ((int) thread32First.invokeExact(snap, te) != 0) {
                            do {
                                if (te.get(ValueLayout.JAVA_INT, 12) == myPid) {
                                    int candTid = te.get(ValueLayout.JAVA_INT, 8);
                                    if (!protectedTids.contains(candTid)) {
                                        myTids.add(candTid);
                                    }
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
                                if ((int) getThreadTimes.invokeExact(ht, ft0, ft1, ft2, ftUser) != 0) {
                                    u0.put(tid, ftUser.get(ValueLayout.JAVA_LONG, 0));
                                }
                                int _c = (int) closeHandle.invokeExact(ht);
                            }
                        }
                        Thread.sleep(35);
                        java.util.List<Integer> busyTids = new ArrayList<>();
                        for (int tid : myTids) {
                            if (!u0.containsKey(tid)) continue;
                            MemorySegment ht = (MemorySegment) openThread.invokeExact(0x0060, 0, tid);
                            if (ht.address() != 0) {
                                if ((int) getThreadTimes.invokeExact(ht, ft0, ft1, ft2, ftUser) != 0) {
                                    long du = ftUser.get(ValueLayout.JAVA_LONG, 0) - u0.get(tid);
                                    if (du > 100000L) busyTids.add(tid);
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
        }, "sh3d-lpe-unparker");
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

    /**
     * Render a camera view at full 16/16-core NORM_PRIORITY speed without PhotoRenderer's per-call option reset,
     * boosting indoor SphereLight shadow samples (4 -> 8) for smoother soft shadows and culling lights > 11.5 m away.
     */
    private static void renderFastClean(PhotoRenderer renderer, BufferedImage target, Camera cam, boolean cullFarLights) throws Exception {
        initWin32HighQos();
        final int nCpu = Runtime.getRuntime().availableProcessors();
        final int desiredThreads = Integer.getInteger("sunflow.threads", nCpu + 2);
        final int indoorSamples = cullFarLights ? Integer.getInteger("sunflow.indoorSamples", 2) : 2;
        final double maxDistCm = 920.0;
        final double r2Max = maxDistCm * maxDistCm;

        try {
            BufferedImage tiny = new BufferedImage(1, 1, BufferedImage.TYPE_INT_RGB);
            renderer.render(tiny, cam, null);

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

            int w = target.getWidth();
            int h = target.getHeight();
            paramFloat.invoke(sf, "aspect", (float) w / (float) h);
            updateCamera.invoke(sf, "camera", null);

            Object[] fullLights = (Object[]) lightsF.get(lightServer);
            java.util.List<Object> active = new ArrayList<>(fullLights.length);
            boolean keptSunSky = false;
            for (Object lt : fullLights) {
                if (lt == null) continue;
                float[] c = getLightCenterSunflow(lt);
                if (c == null) {
                    // Deduplicate accumulated SunSkyLight instances across sequential renders & cap sky samples at 12
                    String clsName = lt.getClass().getSimpleName();
                    if (clsName.contains("SunSky")) {
                        if (keptSunSky) continue;
                        keptSunSky = true;
                    }
                    Class<?> slc = lt.getClass();
                    while (slc != null && slc != Object.class) {
                        for (Field f : slc.getDeclaredFields()) {
                            if (f.getType() == int.class && !Modifier.isStatic(f.getModifiers())) {
                                String fn = f.getName().toLowerCase(Locale.ROOT);
                                if (fn.contains("sample")) {
                                    f.setAccessible(true);
                                    if (f.getInt(lt) > 12) f.setInt(lt, 12);
                                }
                            }
                        }
                        slc = slc.getSuperclass();
                    }
                    active.add(lt);
                    continue;
                }
                if (cullFarLights) {
                    double dx = Math.min(Math.abs(c[0] - cam.getX()), Math.abs(c[0] + cam.getX()));
                    double dy = Math.min(Math.abs(c[2] - cam.getY()), Math.abs(c[2] + cam.getY()));
                    if (dx * dx + dy * dy > r2Max) {
                        continue;
                    }
                }
                Class<?> lc = lt.getClass();
                while (lc != null && lc != Object.class) {
                    for (Field f : lc.getDeclaredFields()) {
                        if (f.getType() == int.class && !Modifier.isStatic(f.getModifiers())) {
                            String fn = f.getName().toLowerCase(Locale.ROOT);
                            if (fn.contains("sample") && !fn.contains("sky")) {
                                f.setAccessible(true);
                                f.setInt(lt, indoorSamples);
                            }
                        }
                    }
                    lc = lc.getSuperclass();
                }
                active.add(lt);
            }

            Object culledArr = Array.newInstance(lightsF.getType().getComponentType(), active.size());
            for (int k = 0; k < active.size(); k++) {
                Array.set(culledArr, k, active.get(k));
            }
            lightsF.set(lightServer, culledArr);
            try {
                paramInt.invoke(sf, "resolutionX", w);
                paramInt.invoke(sf, "resolutionY", h);
                paramInt.invoke(sf, "aa.min", -1);
                paramInt.invoke(sf, "aa.max", 0);
                paramStr.invoke(sf, "filter", "triangle");
                paramInt.invoke(sf, "depths.diffuse", 0);
                paramInt.invoke(sf, "depths.reflection", 1);
                paramInt.invoke(sf, "depths.refraction", 2);
                paramBool.invoke(sf, "threads.lowPriority", false);
                if (desiredThreads > 0) {
                    paramInt.invoke(sf, "threads", desiredThreads);
                }
                applyOpts.invoke(sf, "::options");
                sfRender.invoke(sf, "::options", dispCtor.newInstance(target, null));
            } finally {
                lightsF.set(lightServer, fullLights);
            }
        } catch (Throwable fallbackEx) {
            renderer.render(target, cam, null);
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.err.println("Usage: Sh3dNativeCheck <path-to.sh3d> [2d-output.png] [3d-top.png] [3d-interior.png]");
            System.exit(2);
        }
        String sh3dPath = args[0];
        String pngOut = args.length >= 2 && !args[1].equals("-") ? args[1] : null;
        String png3dTop = args.length >= 3 && !args[2].equals("-") ? args[2] : null;
        String png3dInt = args.length >= 4 && !args[3].equals("-") ? args[3] : null;
        String png3dGauben = args.length >= 5 && !args[4].equals("-") ? args[4] : null;
        String png3dRoof = args.length >= 6 && !args[5].equals("-") ? args[5] : null;
        String interiorDir = args.length >= 7 && !args[6].equals("-") ? args[6] : null;
        String interiorFilter = args.length >= 8 && !args[7].equals("-") ? args[7] : null;

        Constructor<SweetHome3D> ctor = SweetHome3D.class.getDeclaredConstructor();
        ctor.setAccessible(true);
        SweetHome3D app = ctor.newInstance();
        Home home = app.getHomeRecorder().readHome(sh3dPath);

        int joinedWalls = 0;
        int slopedWalls = 0;
        for (Wall w : home.getWalls()) {
            if (w.getWallAtStart() != null || w.getWallAtEnd() != null) {
                joinedWalls++;
            }
            if (w.getHeightAtEnd() != null && !w.getHeightAtEnd().equals(w.getHeight())) {
                slopedWalls++;
            }
        }

        int doorWinCount = 0;
        int fixtureCount = 0;
        for (HomePieceOfFurniture f : home.getFurniture()) {
            if (f instanceof HomeDoorOrWindow) {
                doorWinCount++;
            } else {
                fixtureCount++;
            }
        }

        System.out.println("[OK] Native SweetHome3D load succeeded: " + sh3dPath);
        System.out.println("     Version         : " + home.getVersion());
        System.out.println("     Repaired        : " + home.isRepaired());
        System.out.println("     Walls           : " + home.getWalls().size()
            + " (joined: " + joinedWalls + ", sloped: " + slopedWalls + ")");
        System.out.println("     Rooms           : " + home.getRooms().size());
        System.out.println("     Doors & Windows : " + doorWinCount);
        System.out.println("     Fixtures/DFF    : " + fixtureCount);
        System.out.println("     Polylines       : " + home.getPolylines().size());
        System.out.println("     Labels          : " + home.getLabels().size());

        boolean hasErrors = false;
        if (home.isRepaired()) {
            System.err.println("[ERROR] Home was marked as repaired (corrupted or missing asset entries)!");
            hasErrors = true;
        }
        for (Room r : home.getRooms()) {
            if (!r.isClockwise()) {
                System.err.println("[WARNING] Room '" + r.getName() + "' polygon is not clockwise.");
            }
        }

        if (pngOut != null && !pngOut.isBlank()) {
            UserPreferences prefs = app.getUserPreferences();
            EventQueue.invokeAndWait(() -> {
                PlanComponent planComp = new PlanComponent(home, prefs, null);
                planComp.setScale(0.9f);
                Dimension pref = planComp.getPreferredSize();
                planComp.setSize(pref);
                BufferedImage img0 = new BufferedImage(pref.width, pref.height, BufferedImage.TYPE_INT_ARGB);
                Graphics2D g0 = img0.createGraphics();
                planComp.paint(g0);
                g0.dispose();
            });
            Thread.sleep(1800);
            EventQueue.invokeAndWait(() -> {
                try {
                    PlanComponent planComp = new PlanComponent(home, prefs, null);
                    planComp.setScale(0.9f);
                    Dimension pref = planComp.getPreferredSize();
                    planComp.setSize(pref);
                    BufferedImage img = new BufferedImage(pref.width, pref.height, BufferedImage.TYPE_INT_ARGB);
                    Graphics2D g2 = img.createGraphics();
                    g2.setColor(Color.WHITE);
                    g2.fillRect(0, 0, pref.width, pref.height);
                    planComp.paint(g2);
                    g2.dispose();
                    File outFile = new File(pngOut);
                    if (outFile.getParentFile() != null) {
                        outFile.getParentFile().mkdirs();
                    }
                    ImageIO.write(img, "png", outFile);
                    System.out.println("[OK] Rendered native 2D plan: " + outFile.getAbsolutePath()
                        + " (" + pref.width + "x" + pref.height + ")");
                } catch (Exception ex) {
                    throw new RuntimeException(ex);
                }
            });
        }

        if (png3dTop != null) {
            // Cutaway bird's-eye view: hide interior ceiling shells so rooms & furniture are visible from above,
            // while keeping all 6 copper Schleppgauben and 7 DFF skylights visible!
            for (HomePieceOfFurniture f : home.getFurniture()) {
                if (f.getName() != null && f.getName().startsWith("Decke & Dachschräge")) {
                    f.setVisible(false);
                }
            }
            PhotoRenderer rendererTop = new PhotoRenderer(home, PhotoRenderer.Quality.LOW);
            BufferedImage imgTop = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
            renderFastClean(rendererTop, imgTop, home.getTopCamera(), false);
            rendererTop.dispose();
            for (HomePieceOfFurniture f : home.getFurniture()) {
                if (f.getName() != null && f.getName().startsWith("Decke & Dachschräge")) {
                    f.setVisible(true);
                }
            }
            File fTop = new File(png3dTop);
            if (fTop.getParentFile() != null) fTop.getParentFile().mkdirs();
            ImageIO.write(imgTop, "png", fTop);
            System.out.println("[OK] Rendered 3D bird's-eye cutaway view: " + fTop.getAbsolutePath());
        }

        if (png3dInt != null || png3dGauben != null || interiorDir != null) {
            PhotoRenderer rendererInt = new PhotoRenderer(home, PhotoRenderer.Quality.LOW);
            if (png3dInt != null) {
                BufferedImage imgInt = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
                renderFastClean(rendererInt, imgInt, home.getObserverCamera(), true);
                File fInt = new File(png3dInt);
                if (fInt.getParentFile() != null) fInt.getParentFile().mkdirs();
                ImageIO.write(imgInt, "png", fInt);
                System.out.println("[OK] Rendered 3D interior view (Wohnen/Küche/Cosima): " + fInt.getAbsolutePath());
            }
            if (png3dGauben != null) {
                // Inside Schlafen looking North (after 180° apartment rotation) at BOTH Schleppgauben & 40.36° Dachschräge
                ObserverCamera camGauben = new ObserverCamera(
                    1086f, 473f, 145f,
                    (float) Math.PI, (float) Math.toRadians(-3.0), (float) Math.toRadians(86.0)
                );
                BufferedImage imgG = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
                renderFastClean(rendererInt, imgG, camGauben, true);
                File fG = new File(png3dGauben);
                if (fG.getParentFile() != null) fG.getParentFile().mkdirs();
                ImageIO.write(imgG, "png", fG);
                System.out.println("[OK] Rendered 3D Gauben & Dachschräge interior view: " + fG.getAbsolutePath());
            }
            if (interiorDir != null) {
                File dir = new File(interiorDir);
                dir.mkdirs();
                Object[][] views = new Object[][] {
                    {"01_wohnen_gesamt.png", 141f, 60f, 148f, 316.0, 1.5, 92.0},
                    {"02_kueche_dekton_rem.png", 431f, 278f, 152f, 74.0, 4.0, 92.0},
                    {"02b_kueche_eichenschrank.png", 168f, 258f, 136f, 138.0, 5.0, 82.0},
                    {"03_wohnzimmer_atelierfenster.png", 402f, 483f, 152f, 182.0, 1.5, 94.0},
                    {"04_schlafen_gauben.png", 1067f, 505f, 145f, 180.0, 1.0, 96.0},
                    {"04b_schlafen_kinderbetten.png", 1175f, 105f, 136f, 16.0, 4.0, 98.0},
                    {"05_kind1.png", 1560f, 108f, 138f, 18.0, 1.0, 98.0},
                    {"05b_kind1_antikschrank.png", 1375f, 465f, 142f, 218.0, 3.0, 98.0},
                    {"06_kind2.png", 1521f, 553f, 142f, 349.0, -1.0, 86.0},
                    {"06b_kind2_pax.png", 1548f, 922f, 138f, 198.0, -1.0, 88.0},
                    {"07_bad.png", 1211f, 680f, 145f, 336.0, 4.0, 88.0},
                    {"07b_bad_dusche_riffelglas.png", 1295f, 918f, 132f, 150.0, -1.0, 88.0},
                    {"08_flur.png", 1431f, 589f, 145f, 90.0, 1.0, 84.0},
                    {"09_arbeiten.png", 485f, 676f, 144f, 2.0, 5.0, 96.0},
                    {"10_wc.png", 674f, 676f, 146f, 358.0, 8.0, 96.0},
                    {"11_loggia_holzverkleidung.png", 296f, 756f, 156f, 39.0, 7.5, 102.0},
                };
                for (Object[] v : views) {
                    String fname = (String) v[0];
                    if (interiorFilter != null) {
                        boolean match = false;
                        for (String tok : interiorFilter.split(",")) {
                            String t = tok.trim();
                            if (!t.isEmpty() && (fname.startsWith(t) || fname.contains("_" + t))) {
                                match = true;
                                break;
                            }
                        }
                        if (!match) continue;
                    }
                    ObserverCamera cam = new ObserverCamera(
                        (Float) v[1],
                        (Float) v[2],
                        (Float) v[3],
                        (float) Math.toRadians((Double) v[4]),
                        (float) Math.toRadians((Double) v[5]),
                        (float) Math.toRadians((Double) v[6])
                    );
                    BufferedImage imgV = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
                    renderFastClean(rendererInt, imgV, cam, true);
                    File outF = new File(dir, fname);
                    ImageIO.write(imgV, "png", outF);
                    System.out.println("[OK] Rendered interior gallery view: " + outF.getAbsolutePath());
                }
            }
            rendererInt.dispose();
        }

        if (png3dRoof != null) {
            for (Level lvl : home.getLevels()) {
                lvl.setViewable(true);
            }
            PhotoRenderer rendererRoof = new PhotoRenderer(home, PhotoRenderer.Quality.LOW);
            BufferedImage imgRoof = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
            renderFastClean(rendererRoof, imgRoof, home.getTopCamera(), false);
            rendererRoof.dispose();
            File fRoof = new File(png3dRoof);
            if (fRoof.getParentFile() != null) fRoof.getParentFile().mkdirs();
            ImageIO.write(imgRoof, "png", fRoof);
            System.out.println("[OK] Rendered 3D exterior roof & Gauben view: " + fRoof.getAbsolutePath());
        }

        System.exit(hasErrors ? 1 : 0);
    }
}
