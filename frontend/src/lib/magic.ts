export const MAX_UPLOAD_BYTES = 10 * 1024 * 1024; // 10 MB

export const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp'] as const;
export const ACCEPTED_EXT = '.jpg,.jpeg,.png,.webp';

type AcceptedMimeType = 'image/jpeg' | 'image/png' | 'image/webp';

export async function sniffImageType(file: File): Promise<AcceptedMimeType | null> {
  const buffer = await file.slice(0, 12).arrayBuffer();
  const bytes = new Uint8Array(buffer);

  // JPEG: ff d8 ff
  if (bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) {
    return 'image/jpeg';
  }

  // PNG: 89 50 4e 47 0d 0a 1a 0a
  if (
    bytes[0] === 0x89 &&
    bytes[1] === 0x50 &&
    bytes[2] === 0x4e &&
    bytes[3] === 0x47 &&
    bytes[4] === 0x0d &&
    bytes[5] === 0x0a &&
    bytes[6] === 0x1a &&
    bytes[7] === 0x0a
  ) {
    return 'image/png';
  }

  // WEBP: "RIFF" at 0-3 and "WEBP" at 8-11
  const riff =
    bytes[0] === 0x52 && // R
    bytes[1] === 0x49 && // I
    bytes[2] === 0x46 && // F
    bytes[3] === 0x46;   // F
  const webp =
    bytes[8] === 0x57 &&  // W
    bytes[9] === 0x45 &&  // E
    bytes[10] === 0x42 && // B
    bytes[11] === 0x50;   // P
  if (riff && webp) {
    return 'image/webp';
  }

  return null;
}
