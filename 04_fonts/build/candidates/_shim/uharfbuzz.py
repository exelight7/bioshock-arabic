"""Minimal ctypes stand-in for the `uharfbuzz` package, backed by the system libharfbuzz.so.0.

shortcut: covers only the API used by tools/vendor/game-arabization/font_add_presforms.py
(Blob.from_file_path, Face, Font, Buffer, shape); install real uharfbuzz if more is needed.
Use: PYTHONPATH=04_fonts/build/candidates/_shim python3 -P font_add_presforms.py ...
"""
import ctypes as C
import ctypes.util

_hb = C.CDLL(ctypes.util.find_library('harfbuzz') or 'libharfbuzz.so.0')
_P = C.c_void_p
for name, res, args in [
    ('hb_blob_create_from_file', _P, [C.c_char_p]),
    ('hb_face_create', _P, [_P, C.c_uint]),
    ('hb_font_create', _P, [_P]),
    ('hb_buffer_create', _P, []),
    ('hb_buffer_add_codepoints', None, [_P, C.POINTER(C.c_uint32), C.c_int, C.c_uint, C.c_int]),
    ('hb_buffer_set_direction', None, [_P, C.c_int]),
    ('hb_buffer_set_script', None, [_P, C.c_uint32]),
    ('hb_buffer_set_language', None, [_P, _P]),
    ('hb_script_from_string', C.c_uint32, [C.c_char_p, C.c_int]),
    ('hb_language_from_string', _P, [C.c_char_p, C.c_int]),
    ('hb_shape', None, [_P, _P, _P, C.c_uint]),
    ('hb_buffer_get_glyph_infos', _P, [_P, C.POINTER(C.c_uint)]),
    ('hb_buffer_get_glyph_positions', _P, [_P, C.POINTER(C.c_uint)]),
]:
    fn = getattr(_hb, name); fn.restype = res; fn.argtypes = args


class GlyphInfo(C.Structure):
    _fields_ = [('codepoint', C.c_uint32), ('mask', C.c_uint32), ('cluster', C.c_uint32),
                ('_v1', C.c_uint32), ('_v2', C.c_uint32)]


class GlyphPosition(C.Structure):
    _fields_ = [('x_advance', C.c_int32), ('y_advance', C.c_int32), ('x_offset', C.c_int32),
                ('y_offset', C.c_int32), ('_v', C.c_uint32)]


class Blob:
    def __init__(self, p): self.p = p
    @classmethod
    def from_file_path(cls, path): return cls(_hb.hb_blob_create_from_file(str(path).encode()))


class Face:
    def __init__(self, blob, index=0): self.p = _hb.hb_face_create(blob.p, index)


class Font:  # hb_font_create: scale defaults to upem, OpenType funcs -> font units like uharfbuzz
    def __init__(self, face): self.p = _hb.hb_font_create(face.p)


class Buffer:
    _DIR = {'ltr': 4, 'rtl': 5, 'ttb': 6, 'btt': 7}

    def __init__(self): self.p = _hb.hb_buffer_create()
    def add_codepoints(self, cps):
        arr = (C.c_uint32 * len(cps))(*cps)
        _hb.hb_buffer_add_codepoints(self.p, arr, len(cps), 0, len(cps))
    direction = property(None, lambda s, v: _hb.hb_buffer_set_direction(s.p, s._DIR[v]))
    script = property(None, lambda s, v: _hb.hb_buffer_set_script(s.p, _hb.hb_script_from_string(v.encode(), -1)))
    language = property(None, lambda s, v: _hb.hb_buffer_set_language(s.p, _hb.hb_language_from_string(v.encode(), -1)))

    def _arr(self, fn, typ):
        n = C.c_uint(); ptr = fn(self.p, C.byref(n))
        return [typ.from_buffer_copy((typ * n.value).from_address(ptr)[i]) for i in range(n.value)] if n.value else []
    glyph_infos = property(lambda s: s._arr(_hb.hb_buffer_get_glyph_infos, GlyphInfo))
    glyph_positions = property(lambda s: s._arr(_hb.hb_buffer_get_glyph_positions, GlyphPosition))


def shape(font, buf, features=None):
    assert not features, 'features not supported by this shim'
    _hb.hb_shape(font.p, buf.p, None, 0)


if __name__ == '__main__':  # self-check: lam+alef must collapse to one cluster-0 ligature in any Arabic font
    import sys
    b = Buffer(); b.add_codepoints([0x644, 0x627]); b.direction = 'rtl'; b.script = 'Arab'; b.language = 'ar'
    shape(Font(Face(Blob.from_file_path(sys.argv[1]))), b)
    print([(i.codepoint, i.cluster) for i in b.glyph_infos], [(p.x_advance, p.x_offset) for p in b.glyph_positions])
