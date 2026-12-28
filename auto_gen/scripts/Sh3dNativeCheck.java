import com.eteks.sweethome3d.SweetHome3D;
import com.eteks.sweethome3d.j3d.PhotoRenderer;
import com.eteks.sweethome3d.model.*;
import com.eteks.sweethome3d.swing.PlanComponent;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.File;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import javax.imageio.ImageIO;

/**
 * Native Sweet Home 3D verification & optional 2D PlanComponent / 3D PhotoRenderer exporter.
 */
public class Sh3dNativeCheck {
    /**
     * Configure Sunflow's BucketRenderer to run at NORM_PRIORITY (instead of default MIN_PRIORITY / EcoQoS,
     * which causes Windows 11 Thread Director on hybrid CPUs like Intel Core Ultra 9 285H to leave the 2 LP-E
     * logical processors idle) and use the requested sunflow.threads count so 100% of logical CPUs stay active.
     */
    private static void configureSunflowFullCpu(PhotoRenderer renderer) {
        try {
            Field sfField = PhotoRenderer.class.getDeclaredField("sunflow");
            sfField.setAccessible(true);
            Object sunflow = sfField.get(renderer);
            if (sunflow != null) {
                Class<?> sfClass = sunflow.getClass();
                Method paramBool = sfClass.getMethod("parameter", String.class, boolean.class);
                Method paramInt = sfClass.getMethod("parameter", String.class, int.class);
                Method applyOpts = sfClass.getMethod("options", String.class);
                paramBool.invoke(sunflow, "threads.lowPriority", false);
                int threads = Integer.getInteger("sunflow.threads", Runtime.getRuntime().availableProcessors());
                if (threads > 0) {
                    paramInt.invoke(sunflow, "threads", threads);
                }
                applyOpts.invoke(sunflow, "::options");
            }
        } catch (Exception ignored) {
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
            configureSunflowFullCpu(rendererTop);
            BufferedImage imgTop = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
            rendererTop.render(imgTop, home.getTopCamera(), null);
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
            configureSunflowFullCpu(rendererInt);
            if (png3dInt != null) {
                BufferedImage imgInt = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
                rendererInt.render(imgInt, home.getObserverCamera(), null);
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
                rendererInt.render(imgG, camGauben, null);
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
                    {"02_kueche_dekton_rem.png", 431f, 278f, 152f, 67.0, 4.0, 84.0},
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
                    {"10_wc.png", 668f, 676f, 148f, 353.0, 6.5, 92.0},
                    {"11_loggia_holzverkleidung.png", 285f, 760f, 145f, 32.0, 6.0, 98.0},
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
                    rendererInt.render(imgV, cam, null);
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
            configureSunflowFullCpu(rendererRoof);
            BufferedImage imgRoof = new BufferedImage(900, 620, BufferedImage.TYPE_INT_RGB);
            rendererRoof.render(imgRoof, home.getTopCamera(), null);
            rendererRoof.dispose();
            File fRoof = new File(png3dRoof);
            if (fRoof.getParentFile() != null) fRoof.getParentFile().mkdirs();
            ImageIO.write(imgRoof, "png", fRoof);
            System.out.println("[OK] Rendered 3D exterior roof & Gauben view: " + fRoof.getAbsolutePath());
        }

        System.exit(hasErrors ? 1 : 0);
    }
}
