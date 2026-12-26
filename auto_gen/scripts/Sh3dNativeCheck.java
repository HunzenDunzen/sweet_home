import com.eteks.sweethome3d.SweetHome3D;
import com.eteks.sweethome3d.model.*;
import com.eteks.sweethome3d.swing.PlanComponent;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.File;
import java.lang.reflect.Constructor;
import javax.imageio.ImageIO;

/**
 * Native Sweet Home 3D verification & optional 2D PlanComponent renderer.
 * Loads a .sh3d file using SweetHome3D's own HomeRecorder (preferXmlEntry=true),
 * verifies that no entries were marked repaired/damaged, checks room winding,
 * and optionally renders the 2D floor plan view to a PNG file.
 */
public class Sh3dNativeCheck {
    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.err.println("Usage: Sh3dNativeCheck <path-to.sh3d> [optional-output.png]");
            System.exit(2);
        }
        String sh3dPath = args[0];
        String pngOut = args.length >= 2 ? args[1] : null;

        Constructor<SweetHome3D> ctor = SweetHome3D.class.getDeclaredConstructor();
        ctor.setAccessible(true);
        SweetHome3D app = ctor.newInstance();
        Home home = app.getHomeRecorder().readHome(sh3dPath);

        int joinedWalls = 0;
        for (Wall w : home.getWalls()) {
            if (w.getWallAtStart() != null || w.getWallAtEnd() != null) {
                joinedWalls++;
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
        System.out.println("     Walls           : " + home.getWalls().size() + " (joined: " + joinedWalls + ")");
        System.out.println("     Rooms           : " + home.getRooms().size());
        System.out.println("     Doors & Windows : " + doorWinCount);
        System.out.println("     Fixtures        : " + fixtureCount);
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
            PlanComponent planComp = new PlanComponent(home, prefs, null);
            planComp.setScale(0.9f);
            Dimension pref = planComp.getPreferredSize();
            planComp.setSize(pref);
            BufferedImage img = new BufferedImage(pref.width, pref.height, BufferedImage.TYPE_INT_ARGB);
            Graphics2D g2 = img.createGraphics();
            // Trigger async 3D top-down silhouette calculation and wait briefly
            planComp.paint(g2);
            Thread.sleep(1500);
            g2.setColor(Color.WHITE);
            g2.fillRect(0, 0, pref.width, pref.height);
            planComp.paint(g2);
            g2.dispose();

            File outFile = new File(pngOut);
            if (outFile.getParentFile() != null) {
                outFile.getParentFile().mkdirs();
            }
            ImageIO.write(img, "png", outFile);
            System.out.println("[OK] Rendered native Sweet Home 3D 2D plan: " + outFile.getAbsolutePath()
                + " (" + pref.width + "x" + pref.height + ")");
        }

        System.exit(hasErrors ? 1 : 0);
    }
}
