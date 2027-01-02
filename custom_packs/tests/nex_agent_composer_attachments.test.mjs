// PRD-044 T01: pure attachment classification and single-picker accept list.
import {
  ATTACHMENT_ACCEPT, MAX_ATTACHMENTS, TEXT_EXTENSIONS,
  classifyAttachmentFile, classifyAttachmentFiles,
} from "../nex/web/nex_agent/shared/composer-attachments.js";

if (MAX_ATTACHMENTS !== 4) throw new Error("max attachments changed");
for (const token of ["image/png", "image/jpeg", "image/webp", ".txt", ".md", ".json", ".csv", ".yaml", ".yml", ".xml", ".log", "text/plain"]) {
  if (!ATTACHMENT_ACCEPT.split(",").includes(token)) throw new Error(`accept missing ${token}`);
}
const cases = [
  [{ name: "photo.PNG", type: "" }, "image"],
  [{ name: "photo.jpg", type: "image/jpeg" }, "image"],
  [{ name: "photo.webp", type: "" }, "image"],
  [{ name: "noext", type: "image/png" }, "image"],
  [{ name: "notes.md", type: "" }, "text"],
  [{ name: "DATA.CSV", type: "text/csv" }, "text"],
  [{ name: "config.yaml", type: "application/yaml" }, "text"],
  [{ name: "doc.pdf", type: "application/pdf" }, "unsupported"],
  [{ name: "archive.zip", type: "application/zip" }, "unsupported"],
  [{ name: "plain", type: "text/plain" }, "unsupported"],
  [{ name: "image.txt", type: "image/png" }, "text"],
  [null, "unsupported"],
];
for (const [file, expected] of cases) {
  const got = classifyAttachmentFile(file);
  if (got !== expected) throw new Error(`classification ${JSON.stringify(file)}: ${got} != ${expected}`);
}
const mixed = classifyAttachmentFiles([
  { name: "a.png", type: "image/png" },
  { name: "b.md", type: "" },
  { name: "c.pdf", type: "application/pdf" },
]);
if (mixed.map(item => item.kind).join(",") !== "image,text,unsupported") {
  throw new Error("mixed classification order/content wrong");
}
if (TEXT_EXTENSIONS.length !== 8) throw new Error("text extensions changed");
console.log("composer attachments helper tests OK");
