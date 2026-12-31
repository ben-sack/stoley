import * as T from 'three'

// WebGL uploads an image on its first use, even if the file was cached.
// Decode catalogue images before upload and yield between upload batches.
// The poster stays over the canvas until the first complete draw.
export async function prepare(gl: T.WebGLRenderer, scene: T.Scene, camera: T.Camera, root: T.Group,
  extra: T.Texture[], signal: AbortSignal) {
  const textures = new Set(extra)
  root.traverse(o => {
    if (!(o instanceof T.Mesh)) return
    for (const value of Object.values(o.material)) {
      if (value instanceof T.Texture && value.image) textures.add(value)
    }
  })
  await Promise.all(Array.from(textures, async texture => {
    const image = texture.image
    if (image instanceof HTMLImageElement) {
      try { await image.decode() } catch { textures.delete(texture) }
    }
  }))
  if (signal.aborted) return
  await gl.compileAsync(scene, camera)
  let start = performance.now()
  for (const texture of Array.from(textures)) {
    if (performance.now() - start > 6) {
      await new Promise<number>(resolve => requestAnimationFrame(resolve))
      start = performance.now()
    }
    if (signal.aborted) return
    gl.initTexture(texture)
  }
}

// Three uses bounding spheres, which are very loose for the long thin
// furniture and floor. Only cull fixed meshes that never cast a shadow.
export function fixedBounds(root: T.Group) {
  const objects: { mesh: T.Object3D; box: T.Box3 }[] = []
  root.updateMatrixWorld(true)
  for (const group of root.children) {
    if (group.name !== 'file_room' && group.name !== 'file_table' && group.name !== 'file_crt' && !group.name.startsWith('file_monitor')) continue
    group.traverseVisible(mesh => {
      if (mesh instanceof T.Mesh && !mesh.castShadow)
        objects.push({ mesh, box: new T.Box3().setFromObject(mesh).expandByScalar(.001) })
    })
  }
  const planes = new T.Frustum(), matrix = new T.Matrix4()
  return (camera: T.Camera) => {
    camera.updateMatrixWorld()
    planes.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse))
    for (const item of objects) item.mesh.visible = planes.intersectsBox(item.box)
  }
}
