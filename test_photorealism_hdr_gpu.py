"""Opt-in headless EGL/GLES3 HDR smoke test (Mesa or other EGL driver).
Tests the actual production copy/tone shader with a rendered FP16 source.
Not a browser, device, world-rendering or performance test.
"""
import ctypes as C
import ctypes.util
import os
from pathlib import Path
import re
import unittest

os.environ.setdefault('EGL_PLATFORM', 'surfaceless')

I, U, P, F = C.c_int, C.c_uint, C.c_void_p, C.c_float


def fn(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = result, args
    return f


class HDRGpuSmoke(unittest.TestCase):
    def test_float_render_target_and_production_tonemap(self):
        egl, gles = C.util.find_library('EGL'), C.util.find_library('GLESv2')
        if not egl or not gles:
            self.skipTest('EGL/GLES libraries unavailable')
        E, G = C.CDLL(egl), C.CDLL(gles)
        e = lambda n, r, *a: fn(E, n, r, *a)
        g = lambda n, r, *a: fn(G, n, r, *a)
        d = e('eglGetDisplay', P, P)(None)
        if not d or not e('eglInitialize', U, P, P, P)(d, None, None):
            self.skipTest('Headless EGL not available')
        ctx = surf = None
        try:
            self.assertTrue(e('eglBindAPI', U, U)(0x30A0))
            cfg, count = P(), I()
            attrs = (I*13)(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038)
            if not e('eglChooseConfig',U,P,P,P,I,P)(d,attrs,C.byref(cfg),1,C.byref(count)) or not count.value:
                self.skipTest('No GLES3 pbuffer configuration')
            ctx = e('eglCreateContext',P,P,P,P,P)(d,cfg,None,(I*3)(0x3098,3,0x3038))
            surf = e('eglCreatePbufferSurface',P,P,P,P)(d,cfg,(I*5)(0x3057,2,0x3056,1,0x3038))
            if not ctx or not surf or not e('eglMakeCurrent',U,P,P,P,P)(d,surf,surf,ctx):
                self.skipTest('GLES3 context unavailable')
            extensions = g('glGetString',C.c_char_p,U)(0x1F03) or b''
            if b'GL_EXT_color_buffer_float' not in extensions:
                self.skipTest('Float render target unsupported')
            def program(vs,fs):
                shaders=[]
                for kind,src in ((0x8B31,vs),(0x8B30,fs)):
                    sh=g('glCreateShader',U,U)(kind); data=C.c_char_p(src.encode())
                    g('glShaderSource',None,U,I,P,P)(sh,1,C.byref(data),None)
                    g('glCompileShader',None,U)(sh);ok=I()
                    g('glGetShaderiv',None,U,U,P)(sh,0x8B81,C.byref(ok))
                    if not ok.value:
                        log=C.create_string_buffer(8192);g('glGetShaderInfoLog',None,U,I,P,P)(sh,len(log),None,log);self.fail(log.value.decode())
                    shaders.append(sh)
                pr=g('glCreateProgram',U)()
                for sh in shaders:g('glAttachShader',None,U,U)(pr,sh)
                g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok))
                self.assertTrue(ok.value,'program failed to link')
                for sh in shaders:g('glDeleteShader',None,U)(sh)
                return pr
            source=Path(__file__).with_name('photorealism_phase2.js').read_text()
            def extract(name,fragment):
                src=re.search(r'const '+name+r'=`(.*?)`;',source,re.S).group(1)
                src=src.replace('precision mediump float;','precision highp float;').replace('varying mediump','varying highp')
                src=re.sub(r'\battribute\b','in',src)
                src=re.sub(r'\bvarying\b','in' if fragment else 'out',src)
                src=src.replace('texture2D','texture')
                if fragment:
                    src=src.replace('gl_FragColor','fragColor')
                    src=src.replace('precision highp float;','precision highp float;\nout highp vec4 fragColor;',1)
                return '#version 300 es\n'+src
            vs=extract('wcP2VS',False)
            scene=program(vs,'#version 300 es\nprecision highp float;out vec4 fragColor;void main(){float v=gl_FragCoord.x<1.?1.1:2.8;fragColor=vec4(vec3(v),1.);}')
            tone=program(vs,extract('wcP2CopyFS',True))
            tex,fb,buf=U(),U(),U()
            g('glGenTextures',None,I,P)(1,C.byref(tex));g('glBindTexture',None,U,U)(0x0DE1,tex)
            g('glTexImage2D',None,U,I,I,I,I,I,U,U,P)(0x0DE1,0,0x881A,2,1,0,0x1908,0x140B,None)
            for k in (0x2800,0x2801):g('glTexParameteri',None,U,U,I)(0x0DE1,k,0x2600)
            g('glGenFramebuffers',None,I,P)(1,C.byref(fb));g('glBindFramebuffer',None,U,U)(0x8D40,fb)
            g('glFramebufferTexture2D',None,U,U,U,U,I)(0x8D40,0x8CE0,0x0DE1,tex,0)
            self.assertEqual(g('glCheckFramebufferStatus',U,U)(0x8D40),0x8CD5)
            g('glGenBuffers',None,I,P)(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf)
            verts=(F*6)(-1,-1,3,-1,-1,3)
            g('glBufferData',None,U,C.c_ssize_t,P,U)(0x8892,C.sizeof(verts),verts,0x88E4)
            g('glViewport',None,I,I,I,I)(0,0,2,1)
            def draw(pr):
                g('glUseProgram',None,U)(pr)
                loc=g('glGetAttribLocation',I,U,C.c_char_p)(pr,b'aPos')
                g('glEnableVertexAttribArray',None,U)(loc)
                g('glVertexAttribPointer',None,U,I,U,C.c_ubyte,I,P)(loc,2,0x1406,0,0,None)
                g('glDrawArrays',None,U,I,I)(4,0,3)
                g('glDisableVertexAttribArray',None,U)(loc)
            # Render two distinct values above 1.0; read from FP16 to verify storage.
            g('glBindTexture',None,U,U)(0x0DE1,0);draw(scene)
            hdr=(F*8)();g('glReadPixels',None,I,I,I,I,U,U,P)(0,0,2,1,0x1908,0x1406,hdr)
            self.assertAlmostEqual(hdr[0],1.1,places=2);self.assertAlmostEqual(hdr[4],2.8,places=2)
            g('glBindFramebuffer',None,U,U)(0x8D40,0);g('glBindTexture',None,U,U)(0x0DE1,tex)
            g('glUseProgram',None,U)(tone)
            loc=g('glGetUniformLocation',I,U,C.c_char_p)(tone,b'rawHDR')
            g('glUniform1f',None,I,F)(loc,1.0);draw(tone)
            rgb=(C.c_ubyte*8)();g('glReadPixels',None,I,I,I,I,U,U,P)(0,0,2,1,0x1908,0x1401,rgb)
            self.assertGreater(rgb[4],rgb[0]+15)
            self.assertLess(rgb[4],255)
            self.assertEqual(g('glGetError',U)(),0)
            print('FP16 source',round(hdr[0],3),round(hdr[4],3),'tone mapped',rgb[0],rgb[4])
        finally:
            e('eglMakeCurrent',U,P,P,P,P)(d,None,None,None)
            if surf:e('eglDestroySurface',U,P,P)(d,surf)
            if ctx:e('eglDestroyContext',U,P,P)(d,ctx)
            e('eglTerminate',U,P)(d)


if __name__=='__main__':
    unittest.main()
