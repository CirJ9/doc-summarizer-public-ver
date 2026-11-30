export function timeAgo(timestamp) {
  if (!timestamp) return 'Added just now';
  const seconds = Math.max(0, Math.floor((Date.now() - timestamp) / 1000));
  if (seconds < 60) return 'Added just now';
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `Added ${minutes} min${minutes === 1 ? '' : 's'} ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `Added ${hours} hour${hours === 1 ? '' : 's'} ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `Added ${days} day${days === 1 ? '' : 's'} ago`;
  return `Added ${new Date(timestamp).toLocaleDateString()}`;
}

export const ACCEPTED_EXTENSIONS = ['.txt', '.pdf', '.docx', '.pptx', '.xlsx', '.md', '.csv'];
export const MAX_FILE_MB = 15;

export function fileExtension(name = '') {
  const dot = name.lastIndexOf('.');
  return dot === -1 ? '' : name.slice(dot).toLowerCase();
}

export function validateFile(file) {
  const ext = fileExtension(file.name);
  if (['.doc', '.ppt', '.xls'].includes(ext)) {
    return `Old ${ext} files aren't supported. Save it as ${ext}x and try again.`;
  }
  if (!ACCEPTED_EXTENSIONS.includes(ext)) {
    return 'Unsupported file. Use .txt, .pdf, .docx, .pptx or .xlsx.';
  }
  if (file.size > MAX_FILE_MB * 1024 * 1024) {
    return `File is too large. The limit is ${MAX_FILE_MB} MB.`;
  }
  return null;
}

export const pad2 = (n) => String(n).padStart(2, '0');
