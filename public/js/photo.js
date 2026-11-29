// Resize locally to keep field submissions small on intermittent connections.
export async function cropPhoto(file) {
  if (!file) return '';
  if (!['image/jpeg','image/png','image/webp'].includes(file.type) || file.size > 12 * 1024 * 1024) {
    throw new Error('Choose a JPEG, PNG, or WebP photo under 12 MB.');
  }
  const uri = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.src = uri;
    await img.decode();
    const ratio = Math.min(1, 768 / Math.max(img.width, img.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(img.width * ratio));
    canvas.height = Math.max(1, Math.round(img.height * ratio));
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = 'white';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    for (const quality of [.74,.55,.36]) {
      const jpeg = canvas.toDataURL('image/jpeg', quality);
      if (jpeg.length <= 235000) return jpeg;
    }
    throw new Error('Choose a smaller field photo.');
  } finally { URL.revokeObjectURL(uri); }
}
