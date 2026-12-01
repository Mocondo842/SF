import loci.formats.ImageReader;
import loci.formats.meta.IMetadata;
import ome.units.quantity.Length;

import java.io.*;
import java.util.*;

/**
 * Dump every plane of an ND2 into individual .raw files, named by Z and CHANNEL.
 *
 * v1 (slice_%04d.raw) threw the channel index away, which later made a 62 Z x 4 C
 * acquisition look like a 248-plane Z stack. v2 always writes z%03d_c%d.raw and
 * records sizeC / sizeZ / sizeT, so the interleave cannot be guessed wrong again.
 *
 * Build: javac -cp "Fiji\jars\*" Nd2Dump.java
 * Run:   java  -cp ".;Fiji\jars\*" Nd2Dump <nd2> <outDir> <metaFile> [forceSizeC forceSizeZ]
 */
public class Nd2Dump {

    private static final String[] PIXEL_TYPES = {
        "int8", "uint8", "int16", "uint16", "int32", "uint32", "float32", "float64"
    };

    public static void main(String[] args) throws Exception {
        if (args.length < 3) {
            System.err.println("usage: Nd2Dump <nd2> <planesOutDir> <metaFile> [forceSizeC forceSizeZ]");
            System.exit(2);
        }
        String path = args[0];
        String outDir = args[1];
        String metaFile = args[2];

        ImageReader reader = new ImageReader();
        reader.setId(path);
        reader.setSeries(0);
        IMetadata meta = null;
        try {
            Object store = reader.getMetadataStore();
            meta = (store instanceof IMetadata) ? (IMetadata) store : null;
        } catch (Exception ignored) {
            // metadata store is optional; the sizeC/sizeZ readout below is what matters
        }

        int w = reader.getSizeX();
        int h = reader.getSizeY();
        int sizeC = reader.getSizeC();
        int sizeZ = reader.getSizeZ();
        int sizeT = reader.getSizeT();
        int count = reader.getImageCount();
        int bpp = reader.getBitsPerPixel();
        int pixelType = reader.getPixelType();
        String typeName = (pixelType >= 0 && pixelType < PIXEL_TYPES.length)
                ? PIXEL_TYPES[pixelType] : ("unknown" + pixelType);

        String note = "reader geometry";
        if (sizeC * sizeZ * Math.max(sizeT, 1) != count) {
            note = "MISMATCH sizeC*sizeZ*sizeT=" + (sizeC * sizeZ * Math.max(sizeT, 1))
                    + " but imageCount=" + count;
            if (args.length >= 5) {
                sizeC = Integer.parseInt(args[3]);
                sizeZ = Integer.parseInt(args[4]);
                sizeT = count / (sizeC * sizeZ);
                note += "; forced to sizeC=" + sizeC + " sizeZ=" + sizeZ + " sizeT=" + sizeT;
            }
        }

        PrintWriter mw = new PrintWriter(new OutputStreamWriter(
                new FileOutputStream(metaFile), "UTF-8"));
        mw.println("# Nd2Dump v2");
        mw.println("source=" + new File(path).getName());
        mw.println("source_bytes=" + new File(path).length());
        mw.println("format=" + reader.getFormat());
        mw.println("seriesCount=" + reader.getSeriesCount());
        mw.println("sizeX=" + w);
        mw.println("sizeY=" + h);
        mw.println("sizeC=" + sizeC);
        mw.println("sizeZ=" + sizeZ);
        mw.println("sizeT=" + sizeT);
        mw.println("imageCount=" + count);
        mw.println("bitsPerPixel=" + bpp);
        mw.println("pixelType=" + pixelType);
        mw.println("dtype=" + typeName);
        mw.println("littleEndian=" + reader.isLittleEndian());
        mw.println("rgb=" + reader.isRGB());
        mw.println("interleaved=" + reader.isInterleaved());
        mw.println("dimensionOrder=" + reader.getDimensionOrder());
        mw.println("geometry_note=" + note);

        for (int c = 0; c < sizeC; c++) {
            String dye = "";
            String em = "";
            try {
                dye = (meta == null) ? "" : String.valueOf(meta.getChannelName(0, c));
            } catch (Exception ignored) {
            }
            try {
                Length emLen = (meta == null) ? null : meta.getChannelEmissionWavelength(0, c);
                if (emLen != null) {
                    em = String.valueOf(emLen.value());
                }
            } catch (Exception ignored) {
            }
            mw.println("channel" + c + ".name=" + dye);
            mw.println("channel" + c + ".emission_nm=" + em);
        }

        Hashtable<String, Object> global = reader.getGlobalMetadata();
        for (String k : global.keySet()) {
            mw.println("G." + k + "=" + global.get(k));
        }
        Hashtable<String, Object> series = reader.getSeriesMetadata();
        for (String k : series.keySet()) {
            mw.println("S." + k + "=" + series.get(k));
        }
        mw.close();

        File dir = new File(outDir);
        dir.mkdirs();
        // Bio-Formats plane order for sizeT == 1 is Z-fastest inside each channel: index = c + sizeC * z.
        for (int i = 0; i < count; i++) {
            int c = sizeC > 0 ? i % sizeC : 0;
            int z = sizeC > 0 ? i / sizeC : i;
            byte[] buf = reader.openBytes(i);
            File outFile = new File(dir, String.format("z%03d_c%d.raw", z, c));
            BufferedOutputStream os = new BufferedOutputStream(new FileOutputStream(outFile));
            os.write(buf);
            os.close();
            if ((i + 1) % 25 == 0) {
                System.out.println("PROGRESS " + (i + 1) + "/" + count);
            }
        }
        System.out.println("DONE planes=" + count + " w=" + w + " h=" + h
                + " sizeC=" + sizeC + " sizeZ=" + sizeZ + " sizeT=" + sizeT
                + " dtype=" + typeName + " note=" + note);
        reader.close();
    }
}
