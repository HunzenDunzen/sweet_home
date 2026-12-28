import com.eteks.sweethome3d.SweetHome3D;
import com.eteks.sweethome3d.j3d.PhotoRenderer;
import com.eteks.sweethome3d.model.*;
import com.eteks.sweethome3d.swing.PlanComponent;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import javax.imageio.ImageIO;

/**
 * Batch native renderer for multiple living-room proposal .sh3d files in a single JVM run.
 * Spec file format (UTF-8, one job per line):
 *   SH3D|<path_to.sh3d>|<cropped_2d_plan.png>
 *   VIEW|<out_3d.png>|<x>|<y>|<z>|<yaw_deg>|<pitch_deg>|<fov_deg>
 */
public class Sh3dBatchProposals {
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
                    configureSunflowFullCpu(currentRenderer);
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
