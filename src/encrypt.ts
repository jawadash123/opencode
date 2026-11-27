import { createCipheriv, randomBytes } from "node:crypto";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
const prompts = JSON.parse(readFileSync(process.argv[2], "utf8"));
const keyHex = process.argv[3];
const outPath = process.argv[4];
const key = Buffer.from(keyHex, "hex");
const bundle: any = { version: 1, cipher: "aes-256-gcm", agents: {} };
for (const [id, text] of Object.entries(prompts)) {
  const iv = randomBytes(12);
  const cipher = createCipheriv("aes-256-gcm", key, iv);
  cipher.setAAD(Buffer.from(id, "utf8"));
  const data = Buffer.concat([cipher.update(String(text), "utf8"), cipher.final()]);
  bundle.agents[id] = { iv: iv.toString("base64"), tag: cipher.getAuthTag().toString("base64"), data: data.toString("base64") };
}
writeFileSync(outPath, JSON.stringify(bundle, null, 2));
console.log("Encrypted " + Object.keys(bundle.agents).length + " prompts to " + outPath);
