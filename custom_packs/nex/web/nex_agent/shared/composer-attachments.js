// Shared composer attachment helpers (PRD-044): single-picker accept list,
// limits and pure file classification (image / text / unsupported) used by the
// Chat composer before uploading to the existing asset/file endpoints.

export const MAX_ATTACHMENTS = 4;
export const IMAGE_TYPES = ["image/png", "image/jpeg", "image/webp"];
export const IMAGE_EXTENSIONS = [".png", ".jpg", ".jpeg", ".webp"];
export const TEXT_EXTENSIONS = [".txt", ".md", ".json", ".csv", ".yaml", ".yml", ".xml", ".log"];
export const ATTACHMENT_ACCEPT = [
  ...IMAGE_TYPES,
  ...TEXT_EXTENSIONS,
  "text/plain",
].join(",");

function fileExtension(name) {
  const value = String(name || "").trim().toLowerCase();
  const dot = value.lastIndexOf(".");
  return dot >= 0 ? value.slice(dot) : "";
}

export function classifyAttachmentFile(file) {
  if (!file || typeof file !== "object") return "unsupported";
  const ext = fileExtension(file.name);
  const mime = String(file.type || "").toLowerCase().split(";")[0].trim();
  if (IMAGE_EXTENSIONS.includes(ext)) return "image";
  if (TEXT_EXTENSIONS.includes(ext)) return "text";
  if (IMAGE_TYPES.includes(mime)) return "image";
  return "unsupported";
}

export function classifyAttachmentFiles(files) {
  return Array.from(files || []).map(file => ({
    file,
    kind: classifyAttachmentFile(file),
  }));
}
