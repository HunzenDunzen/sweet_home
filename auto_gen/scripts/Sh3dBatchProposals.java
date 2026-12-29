import com.eteks.sweethome3d.SweetHome3D;
import com.eteks.sweethome3d.j3d.PhotoRenderer;
import com.eteks.sweethome3d.model.*;
import com.eteks.sweethome3d.swing.PlanComponent;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.lang.foreign.*;
import java.lang.invoke.MethodHandle;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.*;
import javax.imageio.ImageIO;

/**
 * Batch native renderer for multiple living-room proposal .sh3d files in a single JVM run.
 * Spec file format (UTF-8, one job per line):
 *   SH3D|<path_to.sh3d>|<cropped_2d_plan.png>
 *   VIEW|<out_3d.png>|<x>|<y>|<z>|<yaw_deg>|<pitch_deg>|<fov_deg>
 */
public class Sh3dBatchProposals {
    private static volatile boolean WIN32_QOS_INITIALIZED = false;
    private static volatile MethodHandle MH_SET_THREAD_AFFINITY;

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
                state.set(ValueLayout.JAVA_INT, 8, 0);
                int _ok1 = (int) setProcInfo.invokeExact(hProc, 4, state, 12);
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
                            if (all[i].getPriority() < Thread.NORM_PRIORITY) all[i].setPriority(Thread.NORM_PRIORITY);
                        }
                    }
                    if (bucketCnt < 3) {
                        try (Arena snapArena = Arena.ofConfined()) {
                            MemorySegment snapP = (MemorySegment) createSnap.invokeExact(0x00000004, 0);
                            MemorySegment teP = snapArena.allocate(28, 4);
                            teP.set(ValueLayout.JAVA_INT, 0, 28);
                            if ((int) thread32First.invokeExact(snapP, teP) != 0) {
                                do {
                                    if (teP.get(ValueLayout.JAVA_INT, 12) == myPid) protectedTids.add(teP.get(ValueLayout.JAVA_INT, 8));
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
                        java.util.List<Integer> myTids = new ArrayList<>();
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
                        Thread.sleep(35);
                        java.util.List<Integer> busyTids = new ArrayList<>();
                        for (int tid : myTids) {
                            if (!u0.containsKey(tid)) continue;
                            MemorySegment ht = (MemorySegment) openThread.invokeExact(0x0060, 0, tid);
                            if (ht.address() != 0) {
                                if ((int) getThreadTimes.invokeExact(ht, ft0, ft1, ft2, ftUser) != 0) {
                                    if (ftUser.get(ValueLayout.JAVA_LONG, 0) - u0.get(tid) > 100000L) busyTids.add(tid);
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

    private static void configureSunflowFullCpu(PhotoRenderer renderer, Camera refCamera) {
        initWin32HighQos();
        final int nCpu = Runtime.getRuntime().availableProcessors();
        final int desiredThreads = Integer.getInteger("sunflow.threads", nCpu + 2);
        try {
            BufferedImage tiny = new BufferedImage(1, 1, BufferedImage.TYPE_INT_RGB);
            renderer.render(tiny, refCamera, null);
            Field sfField = PhotoRenderer.class.getDeclaredField("sunflow");
            sfField.setAccessible(true);
            Object sunflow = sfField.get(renderer);
            if (sunflow != null) {
                Class<?> sfClass = sunflow.getClass();
                Method paramBool = sfClass.getMethod("parameter", String.class, boolean.class);
                Method paramInt = sfClass.getMethod("parameter", String.class, int.class);
                Method applyOpts = sfClass.getMethod("options", String.class);
                paramBool.invoke(sunflow, "threads.lowPriority", false);
                if (desiredThreads > 0) paramInt.invoke(sunflow, "threads", desiredThreads);
                applyOpts.invoke(sunflow, "::options");
            }
        } catch (Exception ignored) {
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.err.println("Usage: Sh3dBatchProposals <spec-file.txt>");
            System.exit(2);
        }

        Constructor<SweetHome3D> ctor = SweetHome3D.class.getDeclaredConstructor();
        ctor.setAccessible(true);
        SweetHome3D app = ctor.newInstance();
        UserPreferences prefs = app.getUserPreferences();

        Home currentHome = null;
        PhotoRenderer currentRenderer = null;

        try (BufferedReader br = new BufferedReader(new FileReader(args[0]))) {
            String line;
            while ((line = br.readLine()) != null) {
                line = line.trim();
                if (line.isEmpty() || line.startsWith("#")) continue;
                String[] parts = line.split("\\|");
                if (parts[0].equals("SH3D")) {
                    if (currentRenderer != null) {
                        currentRenderer.dispose();
                        currentRenderer = null;
                    }
                    String sh3dPath = parts[1];
                    String planPngPath = parts.length >= 3 && !parts[2].equals("-") ? parts[2] : null;
                    currentHome = app.getHomeRecorder().readHome(sh3dPath);
                    if (currentHome.isRepaired()) {
                        System.err.println("[ERROR] Home marked repaired: " + sh3dPath);
                        System.exit(1);
                    }
                    System.out.println("[OK] Loaded variant SH3D: " + sh3dPath);

                    if (planPngPath != null) {
                        final Home hRef = currentHome;
                        EventQueue.invokeAndWait(() -> {
                            PlanComponent pc = new PlanComponent(hRef, prefs, null);
                            pc.setScale(0.9f);
                            Dimension pref = pc.getPreferredSize();
                            pc.setSize(pref);
                            BufferedImage tmp = new BufferedImage(pref.width, pref.height, BufferedImage.TYPE_INT_ARGB);
                            Graphics2D g0 = tmp.createGraphics();
                            pc.paint(g0);
                            g0.dispose();
                        });
                        Thread.sleep(900);
                        EventQueue.invokeAndWait(() -> {
                            try {
                                PlanComponent pc = new PlanComponent(hRef, prefs, null);
                                pc.setScale(0.9f);
                                Dimension pref = pc.getPreferredSize();
                                pc.setSize(pref);
                                BufferedImage full = new BufferedImage(pref.width, pref.height, BufferedImage.TYPE_INT_RGB);
                                Graphics2D g2 = full.createGraphics();
                                g2.setColor(Color.WHITE);
                                g2.fillRect(0, 0, pref.width, pref.height);
                                pc.paint(g2);
                                g2.dispose();
                                // Crop top-left (North-West after 180° apartment rotation) living/dining/kitchen area
                                int cw = Math.min(pref.width, (int) Math.round(pref.width * 0.50));
                                int ch = Math.min(pref.height, (int) Math.round(pref.height * 0.66));
                                BufferedImage crop = full.getSubimage(0, 0, cw, ch);
                                File fPlan = new File(planPngPath);
                                if (fPlan.getParentFile() != null) fPlan.getParentFile().mkdirs();
                                ImageIO.write(crop, "png", fPlan);
                                System.out.println("[OK] Rendered 2D living crop: " + fPlan.getAbsolutePath());
                            } catch (Exception ex) {
                                throw new RuntimeException(ex);
                            }
                        });
                    }
                    currentRenderer = new PhotoRenderer(currentHome, PhotoRenderer.Quality.LOW);
                    configureSunflowFullCpu(currentRenderer, currentHome.getObserverCamera());
                } else if (parts[0].equals("VIEW")) {
                    if (currentRenderer == null) {
                        throw new IllegalStateException("VIEW before SH3D in spec file");
                    }
                    String outPng = parts[1];
                    float x = Float.parseFloat(parts[2]);
                    float y = Float.parseFloat(parts[3]);
                    float z = Float.parseFloat(parts[4]);
                    double yawDeg = Double.parseDouble(parts[5]);
                    double pitchDeg = Double.parseDouble(parts[6]);
                    double fovDeg = Double.parseDouble(parts[7]);
                    ObserverCamera cam = new ObserverCamera(
                        x, y, z,
                        (float) Math.toRadians(yawDeg),
                        (float) Math.toRadians(pitchDeg),
                        (float) Math.toRadians(fovDeg)
                    );
                    BufferedImage img = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
                    currentRenderer.render(img, cam, null);
                    File outF = new File(outPng);
                    if (outF.getParentFile() != null) outF.getParentFile().mkdirs();
                    ImageIO.write(img, "png", outF);
                    System.out.println("[OK] Rendered proposal view: " + outF.getAbsolutePath());
                }
            }
        } finally {
            if (currentRenderer != null) {
                currentRenderer.dispose();
            }
        }
        // Force JVM shutdown because Swing/AWT EventDispatchThread & Java3D threads are non-daemon
        System.exit(0);
    }
}
