"""Tiny point-splat rasterizer for visibility audits.

Each Gaussian is drawn as a screen-space disc with a unique ID. The depth
buffer resolves occlusion, so the surviving IDs are the Gaussians that
contribute to that view.
"""
from __future__ import annotations

import numpy as np
import moderngl
from plyfile import PlyData


def load_splat(path):
    d = PlyData.read(path)["vertex"]
    pos = np.stack([d["x"], d["y"], d["z"]], 1).astype(np.float32)
    col = 0.5 + 0.28209479177387814 * np.stack(
        [d["f_dc_0"], d["f_dc_1"], d["f_dc_2"]], 1).astype(np.float32)
    col = np.clip(col, 0, 1)
    op = 1.0 / (1.0 + np.exp(-d["opacity"].astype(np.float32)))
    sc = np.exp(np.stack([d["scale_0"], d["scale_1"], d["scale_2"]], 1)
                .astype(np.float32))
    return dict(pos=pos, col=col, opacity=op, scale=sc)


def effective_radius(scale):
    """Area-equivalent in-plane radius: sqrt(second-largest * largest)."""
    s = np.sort(np.asarray(scale), axis=1)
    return np.sqrt(s[:, 2] * s[:, 1])


def normalize(v):
    n = np.linalg.norm(v)
    return v / max(n, 1e-12)


def look_at(eye, target, up=(0, 1, 0)):
    eye = np.asarray(eye, np.float64)
    target = np.asarray(target, np.float64)
    f = normalize(target - eye)
    s = normalize(np.cross(f, np.asarray(up, np.float64)))
    u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3] = s; m[1, :3] = u; m[2, :3] = -f
    m[0, 3] = -s @ eye; m[1, 3] = -u @ eye; m[2, 3] = f @ eye
    return m


def perspective(fovy_deg, aspect, near=0.01, far=20.0):
    f = 1.0 / np.tan(np.deg2rad(fovy_deg) / 2.0)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def encode_ids(n):
    ids = np.arange(1, n + 1, dtype=np.uint32)
    rgb = np.stack([(ids & 255), ((ids >> 8) & 255), ((ids >> 16) & 255)],
                   1).astype(np.float32) / 255.0
    return rgb


class SplatRaster:
    def __init__(self, pos, col, radius, size=512, fovy=45.0):
        self.pos = np.asarray(pos, np.float32)
        self.col = np.asarray(col, np.float32)
        self.radius = np.asarray(radius, np.float32)
        self.size = size
        self.fovy = fovy
        self.ctx = moderngl.create_standalone_context(require=330)
        self.color_tex = self.ctx.texture((size, size), 4, dtype="f1")
        self.depth_tex = self.ctx.depth_texture((size, size))
        self.fbo = self.ctx.framebuffer(
            color_attachments=[self.color_tex], depth_attachment=self.depth_tex)
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.ctx.enable(moderngl.PROGRAM_POINT_SIZE)
        self.ctx.depth_func = "<"
        self.prog_id = self.ctx.program(
            vertex_shader="""
#version 330
in vec3 in_pos; in vec3 in_id; in float in_radius;
uniform mat4 uVP; uniform float uFocal;
out vec3 v_id;
void main(){
  vec4 clip = uVP * vec4(in_pos, 1.0);
  gl_Position = clip;
  gl_PointSize = clamp(2.0*in_radius*uFocal/max(clip.w,0.05), 1.5, 48.0);
  v_id = in_id;
}""",
            fragment_shader="""
#version 330
in vec3 v_id; out vec4 f;
void main(){
  vec2 q = gl_PointCoord*2.0-1.0;
  if(dot(q,q) > 1.0) discard;
  f = vec4(v_id, 1.0);
}""")
        self.prog_rgb = self.ctx.program(
            vertex_shader="""
#version 330
in vec3 in_pos; in vec3 in_col; in float in_radius;
uniform mat4 uVP; uniform float uFocal;
out vec3 v_col;
void main(){
  vec4 clip = uVP * vec4(in_pos, 1.0);
  gl_Position = clip;
  gl_PointSize = clamp(2.0*in_radius*uFocal/max(clip.w,0.05), 1.5, 48.0);
  v_col = in_col;
}""",
            fragment_shader="""
#version 330
in vec3 v_col; out vec4 f;
vec3 srgb(vec3 c){ return pow(clamp(c,0.0,1.0), vec3(1.0/2.2)); }
void main(){
  vec2 q = gl_PointCoord*2.0-1.0;
  if(dot(q,q) > 1.0) discard;
  f = vec4(srgb(v_col), 1.0);
}""")

    def _vp(self, eye, target):
        v = look_at(eye, target)
        p = perspective(self.fovy, 1.0, 0.01, 20.0)
        return (p @ v).astype("f4")

    def _draw(self, prog, attr, out_attr, eye, target):
        vp = self._vp(eye, target)
        focal = self.size / (2.0 * np.tan(np.deg2rad(self.fovy) / 2.0))
        prog["uVP"].write(vp.T.tobytes())
        prog["uFocal"].value = float(focal)
        buf = self.ctx.buffer(np.hstack([self.pos, out_attr, self.radius[:, None]])
                              .astype("f4").tobytes())
        vao = self.ctx.vertex_array(
            prog, [(buf, "3f 3f 1f", "in_pos", attr, "in_radius")])
        self.fbo.use()
        self.fbo.clear(0.0, 0.0, 0.0, 1.0, depth=1.0)
        vao.render(moderngl.POINTS, vertices=len(self.pos))
        vao.release(); buf.release()

    def render_ids(self, eye, target):
        ids = encode_ids(len(self.pos))
        self._draw(self.prog_id, "in_id", ids, eye, target)
        raw = np.frombuffer(self.fbo.read(components=4, dtype="f1"),
                            np.uint8).reshape(self.size, self.size, 4)
        code = (raw[..., 0].astype(np.uint32) |
                (raw[..., 1].astype(np.uint32) << 8) |
                (raw[..., 2].astype(np.uint32) << 16))
        return code

    def render_rgb(self, eye, target, path):
        self._draw(self.prog_rgb, "in_col", self.col, eye, target)
        raw = self.fbo.read(components=4, dtype="f1")
        from PIL import Image
        img = np.frombuffer(raw, np.uint8).reshape(self.size, self.size, 4)
        Image.fromarray(img[..., :3]).save(path, optimize=True)
