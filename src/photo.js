// Prepares a chosen photo for Stella. The service shrinks every picture to fit 1024 × 1024 before
// the model sees it, so a larger photo is shrunk here to the same size. The model then gets the same
// detail as before, and phone photos fit under the service's 2 MB limit.
//
// Nothing else is given up: a photo that already fits is sent byte for byte as it is, and a shrunk
// photo is saved losslessly as PNG. Only if that PNG would be over 2 MB is it saved as JPEG at a
// quality higher than the service's own, which re-encodes every picture as JPEG at quality 85.

export const LONGEST = 1024;
export const SENT_LIMIT = 2 * 1024 * 1024;
export const CHOSEN_LIMIT = 20 * 1024 * 1024;
export const TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const JPEG_QUALITIES = [0.95, 0.9];

export class PhotoError extends Error {
 constructor(reason) { super(reason); this.reason = reason; }
}

export function fittedSize(width, height, longest = LONGEST) {
 const scale = Math.min(1, longest / Math.max(width, height));
 return {width: Math.max(1, Math.round(width * scale)), height: Math.max(1, Math.round(height * scale))};
}

// `tools` lets tests run without a browser: decode(file) -> {width, height, close()},
// encode(bitmap, size, type, quality) -> Blob, read(blob) -> data URL.
export async function preparePhoto(file, tools = browserTools()) {
 if (!TYPES.includes(file.type)) throw new PhotoError('type');
 if (file.size > CHOSEN_LIMIT) throw new PhotoError('size');
 const bitmap = await tools.decode(file).catch(() => { throw new PhotoError('unreadable'); });
 try {
  const size = fittedSize(bitmap.width, bitmap.height);
  if (size.width === bitmap.width && size.height === bitmap.height && file.size <= SENT_LIMIT)
   return {image: await tools.read(file), width: bitmap.width, height: bitmap.height, changed: false};
  for (const [type, quality] of [['image/png'], ...JPEG_QUALITIES.map(q => ['image/jpeg', q])]) {
   const blob = await tools.encode(bitmap, size, type, quality);
   // A browser that cannot write a type gives PNG instead; only accept what was asked for.
   if (blob && blob.type === type && blob.size <= SENT_LIMIT)
    return {image: await tools.read(blob), ...size, changed: true};
  }
  throw new PhotoError('size');
 } finally {
  bitmap.close?.();
 }
}

export function browserTools() {
 return {
  // Applies the photo's own orientation, as the service does.
  decode: file => createImageBitmap(file, {imageOrientation: 'from-image'}),
  async encode(bitmap, {width, height}, type, quality) {
   const canvas = document.createElement('canvas');
   canvas.width = width; canvas.height = height;
   const context = canvas.getContext('2d');
   context.imageSmoothingEnabled = true;
   context.imageSmoothingQuality = 'high';
   context.drawImage(bitmap, 0, 0, width, height);
   return new Promise(resolve => canvas.toBlob(resolve, type, quality));
  },
  read: blob => new Promise((resolve, reject) => {
   const reader = new FileReader();
   reader.onload = () => resolve(String(reader.result));
   reader.onerror = () => reject(reader.error);
   reader.readAsDataURL(blob);
  }),
 };
}
