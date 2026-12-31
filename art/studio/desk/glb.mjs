// Reading and writing for prep.mjs and pack.mjs.
import { createRequire } from 'module'
import { pathToFileURL } from 'url'
import path from 'path'
const need = createRequire(path.resolve(process.env.STUDIO_NODE || '.', 'package.json')), load = async (n) => import(pathToFileURL(need.resolve(n)).href)
const { NodeIO } = await load('@gltf-transform/core')
export const X = await load('@gltf-transform/extensions'), F = await load('@gltf-transform/functions'), sharp = (await load('sharp')).default
export const { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer')
await MeshoptDecoder.ready; await MeshoptEncoder.ready
export const io = new NodeIO().registerExtensions(X.ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder })
// Blender reads neither packed geometry nor AVIF
export async function unpack(doc) {
  for (const t of doc.getRoot().listTextures()) if (t.getMimeType() === 'image/avif') t.setImage(await sharp(Buffer.from(t.getImage())).png().toBuffer()).setMimeType('image/png')
  await doc.transform(F.dequantize()); doc.getRoot().listExtensionsUsed().filter((e) => [X.EXTMeshoptCompression.EXTENSION_NAME, X.KHRMeshQuantization.EXTENSION_NAME, X.EXTTextureAVIF.EXTENSION_NAME].includes(e.extensionName)).forEach((e) => e.dispose())
}
