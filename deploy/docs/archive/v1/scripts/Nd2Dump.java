import loci.formats.ImageReader;
import java.io.*;
import java.util.*;

public class Nd2Dump {
  public static void main(String[] args) throws Exception {
    String path = args[0];
    String outDir = args[1];
    String metaFile = args[2];
    ImageReader r = new ImageReader();
    r.setId(path);
    int series = 0;
    r.setSeries(series);
    int w = r.getSizeX();
    int h = r.getSizeY();
    int count = r.getImageCount();
    int bpp = r.getBitsPerPixel();
    PrintWriter mw = new PrintWriter(new OutputStreamWriter(new FileOutputStream(metaFile), "UTF-8"));
    mw.println("seriesCount=" + r.getSeriesCount());
    mw.println("sizeX=" + w);
    mw.println("sizeY=" + h);
    mw.println("imageCount=" + count);
    mw.println("bitsPerPixel=" + bpp);
    mw.println("pixelType=" + r.getPixelType());
    mw.println("format=" + r.getFormat());
    mw.println("littleEndian=" + r.isLittleEndian());
    mw.println("interleaved=" + r.isInterleaved());
    mw.println("rgb=" + r.isRGB());
    Hashtable<String, Object> g = r.getGlobalMetadata();
    for (String k : g.keySet()) { mw.println("G." + k + "=" + g.get(k)); }
    Hashtable<String, Object> s = r.getSeriesMetadata();
    for (String k : s.keySet()) { mw.println("S." + k + "=" + s.get(k)); }
    mw.close();
    File dir = new File(outDir);
    dir.mkdirs();
    for (int i = 0; i < count; i++) {
      byte[] buf = r.openBytes(i);
      FileOutputStream fo = new FileOutputStream(String.format("%s/slice_%04d.raw", outDir, i + 1));
      BufferedOutputStream ou = new BufferedOutputStream(fo);
      ou.write(buf);
      ou.close();
      if ((i + 1) % 25 == 0) System.out.println("PROGRESS " + (i + 1) + "/" + count);
    }
    System.out.println("DONE planes=" + count + " w=" + w + " h=" + h + " bpp=" + bpp + " pixelType=" + r.getPixelType());
    r.close();
  }
}
