"""Native adapter: C++ simulation and shared draw list -> OpenGL 3.3."""
import ctypes as c
import secrets

import moderngl as gl
from PIL import Image

from tools.build import ROOT, build

ASSETS = ROOT / 'web'
IMAGES = ('ui.png', 'ignis.jpg', 'nord.jpg', 'titan.jpg', 'volt.jpg', 'sky.jpg')
SOUNDS = ('click', 'select', 'launch', 'transform', 'smash', 'burst', 'block', 'win', 'lose')


class Packet(c.Structure):
    _fields_ = [(name, c.c_int) for name in
                'vertex_count batch_count control_count sounds preferences wins phase round cursor'.split()]


def load_game(preferences=4, wins=0):
    lib = c.CDLL(str(build()))
    lib.game_init.argtypes = (c.c_uint32, c.c_int, c.c_int)
    lib.game_init.restype = None
    lib.window_state.argtypes = (c.c_int, c.c_int)
    lib.window_state.restype = None
    lib.key.argtypes = (c.c_int,)
    lib.pointer.argtypes = (c.c_int, c.c_float, c.c_float)
    lib.frame.argtypes = (c.c_float, c.c_int, c.c_int)
    lib.frame.restype = c.POINTER(Packet)
    lib.vertices.restype = lib.view.restype = c.c_void_p
    lib.batches.restype = c.POINTER(c.c_int)
    lib.game_init(secrets.randbits(32), preferences, wins)
    return lib


class Renderer:
    """The Kivy window owns the current context; don't open a second one."""
    def __init__(self, game, context=None):
        self.game = game
        self.ctx = context or gl.get_context()
        if self.ctx.version_code < 330:
            raise RuntimeError("BEASTCORE requires OpenGL 3.3 or later")
        self.vertices = game.vertices()
        self.camera = game.view()
        self.batches = game.batches()

        def shader(name):
            return '#version 330 core\n' + (ASSETS / 'shaders' / name).read_text(encoding='utf8')

        self.program = self.ctx.program(vertex_shader=shader('game.vert'), fragment_shader=shader('game.frag'))
        self.vbo = self.ctx.buffer(reserve=28 * 240000, dynamic=True)
        self.vao = self.ctx.vertex_array(self.program, [(self.vbo, '3f 3f 4f1', 'position', 'normal', 'color')])
        # Kivy resets the currently bound VAO after a Callback. Give it an
        # empty VAO so our stream attributes survive the next canvas update.
        self.kivy_vao = self.ctx.vertex_array(self.program, [])
        self.textures = []
        for name in IMAGES:
            with Image.open(ASSETS / 'art' / name) as image:
                texture = self.ctx.texture(image.size, 4, image.convert('RGBA').tobytes())
            texture.repeat_x = texture.repeat_y = False
            texture.build_mipmaps()
            texture.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            self.textures.append(texture)

    def draw(self, dt, width, height):
        info = self.game.frame(dt, width, height).contents
        if info.batch_count < 0:
            raise BufferError('Frame exceeds draw list capacity')
        ctx = self.ctx
        ctx.screen.use()
        ctx.viewport = (0, 0, width, height)
        ctx.screen.depth_mask = True
        ctx.depth_func = '<='
        ctx.clear(.02, .055, .13)
        self.vbo.write((c.c_ubyte * (28 * info.vertex_count)).from_address(self.vertices))
        self.program['viewProjection'].write(c.string_at(self.camera, 64))
        self.program['eye'].write(c.string_at(self.camera + 64, 12))
        for i in range(0, info.batch_count * 3, 3):
            layer, first, count = self.batches[i:i + 3]
            self.program['world'].value = int(layer < 0)
            if layer >= 0:
                self.textures[layer].use(0)
            flags = gl.DEPTH_TEST if layer < 0 else 0
            ctx.screen.depth_mask = layer == -1
            if layer != -1:
                flags |= gl.BLEND
                ctx.blend_func = gl.SRC_ALPHA, gl.ONE if layer == -3 else gl.ONE_MINUS_SRC_ALPHA
            ctx.enable_only(flags)
            self.vao.render(gl.TRIANGLES, count, first)
        ctx.screen.depth_mask = True
        self.kivy_vao.render(vertices=0)
        return info
