// Bio-Formats conversion: Nikon .nd2 -> per-slice TIFF (hoogenboom-group/SF pipeline)
// generated for ImageSF deployment
setBatchMode(true);
nd2 = "C:/Users/<LAB_USER>/APP/ImageSF/data/in/b3bupai  0.418um 2048 -10degree - Deconvolved 20 iterations, Type Richardson-Lucy.nd2";
outDir = "C:/Users/<LAB_USER>/APP/ImageSF/data/in/planes/";
File.makeDirectory(outDir);
print("STEP=import nd2");
run("Bio-Formats Importer", "open=[" + nd2 + "] autoscale=false view=Hyperstack stack_order=XYCZT split_channels=false");
title = getTitle();
sliceCount = nSlices;
print("TITLE=" + title);
print("INFO W=" + getWidth() + " H=" + getHeight() + " slices=" + sliceCount + " C=" + getNChannels() + " Z=" + getNSlices() + " T=" + getNFrames() + " BIT=" + getBitDepth() + " TYPE=" + getImageType());
print("CAL PIXW_um=" + getPixelWidth() + " PIXH_um=" + getPixelHeight() + " PIXD_um=" + getPixelDepth());
print("STEP=export slices");
for (i = 1; i <= sliceCount; i++) {
  setSlice(i);
  saveAs("Tiff", outDir + "slice_" + IJ.pad(i, 4));
  if (i % 25 == 0) print("PROGRESS " + i + "/" + sliceCount);
}
print("STEP=done slices=" + sliceCount);
print("RESULT OK W=" + getWidth() + " H=" + getHeight() + " slices=" + sliceCount + " bit=" + getBitDepth());
setBatchMode(false);
