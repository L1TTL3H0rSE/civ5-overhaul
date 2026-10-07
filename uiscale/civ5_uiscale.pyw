"""Civ5 (DX11) UI scale for 4K: launcher that rescales the game UI without touching game code.

Steam > Civ5 > Properties > Launch options:
    "C:\\Python313\\pythonw.exe" "<this folder>\\civ5_uiscale.pyw" %command%

Starts CivilizationV_DX11.exe 1.0.3.279 and keeps running next to it. Game files are
not modified; to uninstall, clear the launch options. Any other exe/version is started
unpatched. The scale is read from civ5_uiscale.ini next to this file (written on the
first run) each time the game starts; the "UI size" slider this adds to the game's
video options changes that file at the next start.

The game's code is left byte-for-byte intact on purpose: this is a Steam CEG build that
checksums its own code and quits (exit code 0x8000DEAD) when a byte differs. So all of
it is done through data:
- clipping: the UI pixel shaders (bytecode in the exe's .shader section) clip by real
  pixels; before the game starts they are rewritten to compare pixel/scale with the clip
  rect, which the UI keeps in layout units;
- layout: after every mode set the UI screen size is divided by the scale and the UI
  projection multiplied by it (plain fields of the app object), so layout and Lua see a
  smaller screen;
- mouse: the game window is subclassed with a tiny WndProc that divides WM_MOUSE* client
  coordinates (except the game's own re-posted WM_MOUSEMOVE, which is already divided);
- text: Assets/DLC/UI_4K (fonts/build_fonts.py) holds glyph pages drawn at 2x and 3x;
  the set matching the scale is copied into the package's skin directory;
- slider: the same directory gets a copy of the options screen with a slider added; it
  and this launcher talk through a file of the game's own user data (see userdata);
- art: with "smooth = 1" the textured UI pixel shaders are replaced by ones that filter
  the texture instead of taking the nearest texel (civ5_uismooth.py, next to this file).

    python civ5_uiscale.pyw --check     self-test against the exe on disk
"""
import ctypes
import ctypes.wintypes as wt
import math
import os
import re
import shutil
import sqlite3
import struct
import subprocess
import sys
import time

try:
    import civ5_uismooth as uismooth
except ImportError:                     # the file is optional: without it art is scaled without smoothing
    uismooth = None

PREF = 0x400000
GET_SCREEN_SIZE = 0x743e80 - PREF   # sanity: starts with mov eax,[APP_PTR]
APP_PTR = 0x2dd1d1c - PREF
SIZE_OFF = 0x644                    # app: UI screen size (int w, int h)
ORTHO_OFF = 0x5f4                   # app: UI ortho matrix, m00 = 2/w, m11 = -2/h
LPARAM_OFF = 0x64c                  # app: lParam of the last mouse message
VIEWPORT_WH = 0x2dd1fc0 - PREF      # viewport width/height used for world -> screen projection
SHADERS = (0x619b000 - PREF, 0x6ac304)  # .shader section: rva, size
CLIP_SHADERS = 33                   # UI pixel shaders with a clip rect (11 per feature level)
CONFIG = {                              # setting -> (default, lowest, highest, its part of a new civ5_uiscale.ini)
    'scale': (2.0, 1.0, 3.0, '''; UI size for civ5_uiscale.pyw, read each time the game starts.
;   1    the game as it is
;   2    everything twice as big (default)
;   3    three times as big
; Values in between (1.5, 2.5) need "smooth = 1" below, or pixels come out uneven.
; The game's screens need about 1024x768 of UI units: on a 3840x2160 screen that is 2.75 at most.
scale = 2
'''),
    'smooth': (1.0, 0.0, 1.0, '''
; How art is enlarged.
;   1    smoothly (default)
;   0    every texel as a hard-edged square
smooth = 1
'''),
}

# The slider. SLIDER: file of the options screen -> ((regex of a place in it, text to add right after), ...)
TIP = 'Size of the whole interface, 1 being the original. Takes effect the next time the game is started.'
SLIDER_XML = f'''            <!-- civ5_uiscale: after VideoPanelBlock, so that it stays usable in a running game; the label is anchored on
                 its own (a Stack keeps the size its children had when it was laid out, and the text grows) -->
            <Label ID="UIScaleLabel" Anchor="R,T" Offset="41,428" ToolTip="{TIP}" />
            <Slider ID="UIScaleSlider" Anchor="R,T" Offset="41,456" Length="230" Style="Slider" WheelSteps="8" ToolTip="{TIP}" />
'''
SLIDER_LUA = '''-- civ5_uiscale: the "UI size" slider. The launcher takes Wanted out of this user data when the game is
-- started the next time, and leaves the size in use there as Scale. An error in here must not take the whole
-- screen with it, so it only gets as far as Lua.log.
print( "civ5_uiscale slider:", pcall( function()
    local data = Modding.OpenUserData( "civ5_uiscale", 1 )
    local now = data.GetValue( "Scale" ) or 1
    local w, h = UIManager:GetScreenSizeVal()
    -- sizes go in quarters from 1 up to the largest that leaves the 1024x768 units the game's screens need
    local steps = math.floor( math.min( 3, w * now / 1024, h * now / 768 ) * 4 ) - 4
    local picked = now
    local function Show( scale )
        picked = scale
        Controls.UIScaleLabel:SetText( "UI size: " .. scale .. ( scale == now and "" or " (after restart)" ) )
    end
    function UIScaleReset()     -- whenever the screen is shown
        local scale = data.GetValue( "Wanted" ) or now
        if steps > 0 then
            Controls.UIScaleSlider:SetValue( ( scale - 1 ) * 4 / steps )
        end
        Show( scale )
    end
    function UIScaleSave()      -- on OK
        if picked ~= ( data.GetValue( "Wanted" ) or now ) then
            data.SetValue( "Wanted", picked )
        end
    end
    Controls.UIScaleSlider:RegisterSliderCallback( function( value )
        Show( 1 + math.floor( value * steps + 0.5 ) / 4 )
    end )
    Controls.UIScaleLabel:SetHide( steps < 1 )
    Controls.UIScaleSlider:SetHide( steps < 1 )
end ) )
'''
SLIDER = {
    'OptionsMenu.xml': ((r'<Box [^>]*ID="VideoPanelBlock".*?</Box>[^\n]*\n', SLIDER_XML),),
    'OptionsMenu.lua': ((r'\A', SLIDER_LUA),            # first in the file: the file itself calls UpdateOptionsDisplay
                        (r'\nfunction OnOK\(\)[^\n]*\n', '\tpcall( UIScaleSave )\n'),
                        (r'\nfunction UpdateOptionsDisplay\(\)[^\n]*\n', '\tpcall( UIScaleReset )\n')),
}

# ---------------------------------------------------------------- shader bytecode
_S = [7, 12, 17, 22] * 4 + [5, 9, 14, 20] * 4 + [4, 11, 16, 23] * 4 + [6, 10, 15, 21] * 4
_K = [int(abs(math.sin(i + 1)) * 2 ** 32) & 0xffffffff for i in range(64)]
M32 = 0xffffffff


def dxbc_checksum(blob):
    """DXBC container hash: MD5 block function over blob[20:] with Microsoft's own padding, no finalisation."""
    data = bytes(blob[20:])
    bits = (len(data) * 8) & M32
    full = len(data) & ~63
    last = data[full:]
    if len(last) >= 56:
        tail = last + b'\x80' + bytes(63 - len(last)) + struct.pack('<I', bits) + bytes(56) + struct.pack('<I', bits >> 2 | 1)
    else:
        tail = struct.pack('<I', bits) + last + b'\x80' + bytes(55 - len(last)) + struct.pack('<I', bits >> 2 | 1)
    st = [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476]
    data = data[:full] + tail
    for off in range(0, len(data), 64):
        m = struct.unpack_from('<16I', data, off)
        a, b, c, d = st
        for i in range(64):
            if i < 16: f, g = (b & c) | (~b & d), i
            elif i < 32: f, g = (d & b) | (~d & c), (5 * i + 1) % 16
            elif i < 48: f, g = b ^ c ^ d, (3 * i + 5) % 16
            else: f, g = c ^ (b | (~d & M32)), (7 * i) % 16
            f = (f + a + _K[i] + m[g]) & M32
            a, d, c = d, c, b
            b = (b + ((f << _S[i] | f >> (32 - _S[i])) & M32)) & M32
        st = [(x + y) & M32 for x, y in zip(st, (a, b, c, d))]
    return struct.pack('<4I', *st)


ADD9, LT10, MUL10, LT8, NOP = 0x09000000, 0x0a000031, 0x0a000038, 0x08000031, 0x0100003a  # opcode | length << 24
IMM4, NEG = 0x00004002, 0x41        # 4-component immediate32 operand; "negate" operand modifier
T_TEMP, T_INPUT, T_IMM, T_CB = 0, 1, 4, 8


def _operand(t, i):
    """-> (tokens, type, negated) of the operand starting at t[i]"""
    tok = t[i]
    n = 1
    typ = tok >> 12 & 0xff
    neg = False
    if tok >> 31:
        neg = t[i + 1] == NEG
        n += 1
    n += (4 if tok & 3 == 2 else 1) if typ == T_IMM else tok >> 20 & 3
    return t[i:i + n], typ, neg


def patch_clip(blob, scale):
    """UI pixel shaders test the clip rect as
           add r, pos, -clip.min ; lt r, r, 0      and      add r, -pos, clip.max ; lt r, r, 0
    Rewrite both, in place and in the same 19 tokens, as
           mul r, pos, 1/scale ; lt r, r, clip.min ; nop    /    mul ... ; lt r, clip.max, r ; nop
    Returns the patched blob, or None if the shader has no such test."""
    if blob[:4] != b'DXBC' or len(blob) < 36:
        return None
    nchunks = struct.unpack_from('<I', blob, 28)[0]
    for off in struct.unpack_from(f'<{nchunks}I', blob, 32):
        if blob[off:off + 4] in (b'SHDR', b'SHEX'):
            break
    else:
        return None
    ver, ntok = struct.unpack_from('<2I', blob, off + 8)
    if ver >> 16 != 0:                  # not a pixel shader
        return None
    t = list(struct.unpack_from(f'<{ntok}I', blob, off + 8))
    inv = list(struct.unpack('<4I', struct.pack('<4f', *[1.0 / scale] * 4)))
    pos, i, hits = set(), 2, 0
    while i < ntok:
        op = t[i] & 0x7ff
        n = t[i + 1] if op == 53 else t[i] >> 24 & 0x7f     # 53 = custom data, length in the next token
        if op == 100 and t[i + 3] == 1:                     # dcl_input_ps_siv vN, position
            pos.add(t[i + 2])
        if t[i] == ADD9 and t[i + 9] == LT10:
            dst = t[i + 1:i + 3]
            a, at, an = _operand(t, i + 3)
            b, bt, bn = _operand(t, i + 3 + len(a))
            if bt == T_INPUT:
                a, at, an, b, bt, bn = b, bt, bn, a, at, an
            ldst, lsrc = t[i + 10:i + 12], t[i + 12:i + 14]
            if (at == T_INPUT and bt == T_CB and an != bn and a[-1] in pos and dst[0] >> 12 & 0xff == T_TEMP
                    and ldst[1] == lsrc[1] == dst[1] and t[i + 14:i + 19] == [IMM4, 0, 0, 0, 0]):
                inp = [a[0] & 0x7fffffff, a[-1]]
                cb = [b[0] & 0x7fffffff] + b[-2:]
                new = [MUL10] + dst + inp + [IMM4] + inv + [LT8] + ldst + (cb + lsrc if an else lsrc + cb) + [NOP]
                assert len(new) == 19
                t[i:i + 19] = new
                hits += 1
                i += 19
                continue
        i += n or ntok                  # malformed stream: stop
    if not hits:
        return None
    out = bytearray(blob)
    struct.pack_into(f'<{ntok}I', out, off + 8, *t)
    out[4:20] = dxbc_checksum(out)
    return bytes(out)


def blobs(data):
    """(offset, blob) of every DXBC container in data"""
    i = -4
    while (i := data.find(b'DXBC', i + 4)) >= 0 and i + 28 <= len(data):
        size = struct.unpack_from('<I', data, i + 24)[0]
        if 36 <= size < 0x100000:
            yield i, data[i:i + size]


# ---------------------------------------------------------------- process access
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
user32 = ctypes.WinDLL('user32', use_last_error=True)
ntdll = ctypes.WinDLL('ntdll')
PDWORD = ctypes.POINTER(wt.DWORD)
for f in ('ReadProcessMemory', 'WriteProcessMemory'):
    getattr(k32, f).argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualProtectEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, PDWORD]
k32.VirtualAllocEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.CreateRemoteThread.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, PDWORD]
k32.CreateRemoteThread.restype = wt.HANDLE
k32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
k32.GetExitCodeThread.argtypes = [wt.HANDLE, PDWORD]
k32.CloseHandle.argtypes = [wt.HANDLE]
k32.K32EnumProcessModulesEx.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD, PDWORD, wt.DWORD]
k32.K32GetModuleBaseNameW.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.LPWSTR, wt.DWORD]
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.Thread32First.argtypes = k32.Thread32Next.argtypes = [wt.HANDLE, ctypes.c_void_p]
k32.OpenThread.restype = wt.HANDLE
k32.ResumeThread.argtypes = [wt.HANDLE]
k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
k32.VirtualQueryEx.restype = ctypes.c_size_t
ntdll.NtQueryInformationProcess.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.ULONG, ctypes.POINTER(wt.ULONG)]
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, PDWORD]
user32.IsWindowVisible.argtypes = user32.IsWindowUnicode.argtypes = [wt.HWND]
user32.GetWindow.argtypes = [wt.HWND, wt.UINT]
user32.GetWindow.restype = wt.HWND


def rd(h, addr, n):
    buf, got = ctypes.create_string_buffer(n), ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, addr, buf, n, ctypes.byref(got)):
        raise OSError(f'read {addr:#x}: error {ctypes.get_last_error()}')
    return buf.raw


def wr(h, addr, data):
    if not k32.WriteProcessMemory(h, addr, data, len(data), None):
        raise OSError(f'write {addr:#x}: error {ctypes.get_last_error()}')


def u32(h, addr):
    return struct.unpack('<I', rd(h, addr, 4))[0]


def image_base(h):
    peb32 = ctypes.c_size_t()
    if ntdll.NtQueryInformationProcess(h, 26, ctypes.byref(peb32), ctypes.sizeof(peb32), None) or not peb32.value:
        raise OSError('not a 32-bit process')                      # ProcessWow64Information
    return u32(h, peb32.value + 8)                                 # PEB32.ImageBaseAddress


# ---------------------------------------------------------------- the three parts
def read_config(here, log):
    """Settings from civ5_uiscale.ini as {name: number}; settings missing from the file are added to it."""
    path = os.path.join(here, 'civ5_uiscale.ini')
    text = open(path, encoding='utf-8-sig', errors='replace').read() if os.path.exists(path) else ''   # Notepad may add a BOM
    out = {}
    for name, (default, low, high, note) in CONFIG.items():
        found = re.search(rf'^\s*{name}\s*=(.*)$', text, re.M)
        if not found:
            open(path, 'a').write(note)
        try:
            out[name] = min(max(float(found.group(1).strip().replace(',', '.')), low), high)
            if out[name] != out[name]:
                raise ValueError('nan')
        except (AttributeError, ValueError):
            out[name] = default
            if found:
                log(f'civ5_uiscale.ini: "{found.group(0).strip()}" is not a number, using {default:g}')
    return out


def write_config(here, name, value):
    """Set one setting in civ5_uiscale.ini, keeping the rest of the file as it is."""
    path = os.path.join(here, 'civ5_uiscale.ini')
    text = open(path, encoding='utf-8-sig', errors='surrogateescape').read() if os.path.exists(path) else ''
    text, n = re.subn(rf'^[ \t]*{name}[ \t]*=.*$', f'{name} = {value:g}', text, count=1, flags=re.M)
    open(path, 'w', encoding='utf-8', errors='surrogateescape').write(text if n else f'{text}{name} = {value:g}\n')


def userdata_file():
    """The file that is Modding.OpenUserData("civ5_uiscale", 1) to the game's Lua"""
    docs = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, docs)     # CSIDL_PERSONAL: Documents, wherever they are
    return os.path.join(docs.value, 'My Games', "Sid Meier's Civilization 5", 'ModUserData', 'civ5_uiscale-1.db')


def userdata(path, sql, *args):
    """One statement on the user data shared with the slider (SLIDER_LUA); returns its first row. Only to be used
    while the game is not running: before it is started or while it is still suspended."""
    db = sqlite3.connect(path)
    try:
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS SimpleValues(Name TEXT Primary Key, Value VARIANT)')   # as the game makes it
            return db.execute(sql, args).fetchone()
    finally:
        db.close()


def options_screen(here, log):
    """{file name: text} of the options screen - EUI's if installed, else the game's own - with the slider added.
    None, with the reason logged, if the slider does not fit in."""
    src = next(filter(os.path.isdir, (os.path.join(here, 'Assets', d, 'Options') for d in ('DLC/UI_bc1', 'UI'))), None)
    if not src:
        log('slider: no options screen found')
        return None
    made = {}
    for name, edits in SLIDER.items():
        text = open(os.path.join(src, name), encoding='latin-1').read()
        for place, added in edits:
            text, n = re.subn(place, lambda m: m.group(0) + added, text, count=1, flags=re.S)
            if not n:
                log(f'slider: {os.path.join(src, name)} has no {place!r}, left as it is')
                return None
        made[name] = text
    return made


def add_slider(here, log):
    """Put the options screen with the slider into the UI_4K skin directory, where it takes the place of the
    original. Made anew at every start (after use_fonts, which empties the directory) to follow EUI's updates."""
    skin = os.path.join(here, 'Assets', 'DLC', 'UI_4K', 'Fonts')
    for name, text in (os.path.isdir(skin) and options_screen(here, log) or {}).items():
        open(os.path.join(skin, name), 'w', encoding='latin-1').write(text)


def use_fonts(here, scale):
    """Fill the UI_4K skin directory with the glyph pages drawn for this scale; left empty, the game uses its own."""
    package = os.path.join(here, 'Assets', 'DLC', 'UI_4K')
    if os.path.isdir(package):
        pages, skin = os.path.join(package, f'x{math.ceil(scale)}'), os.path.join(package, 'Fonts')
        shutil.rmtree(skin, ignore_errors=True)
        if os.path.isdir(pages):
            shutil.copytree(pages, skin, dirs_exist_ok=True)
        else:
            os.makedirs(skin, exist_ok=True)


def new_shaders(found, scale, smooth):
    """(offset, new blob) for the UI pixel shaders among found = [(offset, blob)], or None if they are not the
    expected set: the clip test rewritten, or with smooth the whole shader replaced where there is one for it.
    They come three feature levels per shader, in a fixed order."""
    ui = [(i, b, p) for i, b in found if (p := patch_clip(b, scale))]
    if len(ui) != CLIP_SHADERS:
        return None
    return [(i, smooth and uismooth.replace(b, n // 3, scale, dxbc_checksum) or p) for n, (i, b, p) in enumerate(ui)]


def patch_shaders(h, base, scale, smooth):
    """Rewrite the UI pixel shaders in the game's memory. All or nothing; returns True when done."""
    addr, size = base + SHADERS[0], SHADERS[1]
    new = new_shaders(list(blobs(rd(h, addr, size))), scale, smooth)
    if not new:
        return False
    old = wt.DWORD()
    k32.VirtualProtectEx(h, addr, size, 0x04, ctypes.byref(old))   # PAGE_READWRITE
    for i, p in new:
        wr(h, addr + i, p)
    k32.VirtualProtectEx(h, addr, size, old.value, ctypes.byref(old))
    return True


def remote_exports(h, mod, names):
    """addresses of exported functions of a 32-bit module loaded in the game"""
    exp = mod + u32(h, mod + u32(h, mod + 0x3c) + 0x78)
    n, funcs = u32(h, exp + 24), mod + u32(h, exp + 28)
    name_rvas = struct.unpack(f'<{n}I', rd(h, mod + u32(h, exp + 32), 4 * n))
    ordinals = struct.unpack(f'<{n}H', rd(h, mod + u32(h, exp + 36), 2 * n))
    out = {}
    for rva, o in zip(name_rvas, ordinals):
        name = rd(h, mod + rva, 16).split(b'\0')[0].decode('latin-1')
        if name in names:
            out[name] = mod + u32(h, funcs + 4 * o)
    return out


def scale_lparam(scale):
    """x86 code: ecx = lParam (x, y as signed words) -> eax = the same with x and y divided by scale, rounded down"""
    k = struct.pack('<I', math.ceil(65536 / scale))                # 16.16 reciprocal, rounded up so that n*scale -> n (n >= 0)
    return bytes.fromhex(
        '0fbfc1'          # movsx eax,cx
        '69c0') + k + bytes.fromhex(                               # imul eax,eax,k
        'c1f810'          # sar eax,16
        '0fb7c0'          # movzx eax,ax
        'c1f910'          # sar ecx,16
        '69c9') + k + bytes.fromhex(                               # imul ecx,ecx,k
        '81e10000ffff'    # and ecx,0FFFF0000h
        '0bc1')           # or eax,ecx


def mouse_code(mem, hwnd, app_ptr, get_long, set_long, scale):
    """-> (thunk, stub): the new WndProc at mem+10h and its installer at mem+80h; [mem] holds the old WndProc"""
    p = lambda v: struct.pack('<I', v & M32)
    divide = scale_lparam(scale) + bytes.fromhex('89442410')       # divide: ...; mov [esp+10h],eax
    own = bytes.fromhex(
        '8b4c2410'        # mov ecx,[esp+10h]       lParam
        'a1') + p(app_ptr) + bytes.fromhex(                        # mov eax,[app]
        '85c0'            # test eax,eax
        '7408'            # jz divide
        '3b88') + p(LPARAM_OFF) + bytes(                           # cmp ecx,[eax+64Ch]
        [0x74, len(divide)])                                       # je pass       the game's own re-posted WM_MOUSEMOVE
    skip = len(own) + len(divide)
    thunk = bytes.fromhex(
        '8b442408'        # mov eax,[esp+8]         msg
        '2d00020000'      # sub eax,200h
        '83f80d') + bytes(                                         # cmp eax,0Dh   WM_MOUSEMOVE..WM_XBUTTONDBLCLK
        [0x77, skip + 5]) + bytes.fromhex(                         # ja pass
        '83f80a') + bytes(                                         # cmp eax,0Ah   WM_MOUSEWHEEL carries screen coords
        [0x74, skip]) + own + divide + b'\xff\x25' + p(mem)        # je pass; ...; pass: jmp [old WndProc]
    args = b'\x6a\xfc\x68' + p(hwnd)                               # push GWL_WNDPROC; push hwnd
    call = lambda f: b'\xb8' + p(f) + b'\xff\xd0'                  # mov eax,f; call eax
    install = b'\xa3' + p(mem) + b'\x68' + p(mem + 0x10) + args + call(set_long)   # mov [mem],eax; push thunk; ...
    stub = args + call(get_long) + b'\x85\xc0\x74' + bytes([len(install)]) + install + b'\xc2\x04\x00'
    return thunk, stub              # stub: old = GetWindowLong(); if (old) SetWindowLong(thunk); ret 4


def hook_mouse(h, pid, base, scale, log):
    """Subclass the game window: WM_MOUSE* client coordinates / scale. Returns False if the window is not there yet."""
    found = []

    @WNDENUMPROC
    def each(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd) and not user32.GetWindow(hwnd, 4):  # GW_OWNER
            found.append(hwnd)
        return True
    user32.EnumWindows(each, 0)
    if not found:
        return False
    hwnd = found[0]
    mods, need = (ctypes.c_void_p * 1024)(), wt.DWORD()
    k32.K32EnumProcessModulesEx(h, mods, ctypes.sizeof(mods), ctypes.byref(need), 1)           # LIST_MODULES_32BIT
    name = ctypes.create_unicode_buffer(260)
    u = next(m for m in mods[:need.value // ctypes.sizeof(ctypes.c_void_p)]
             if k32.K32GetModuleBaseNameW(h, m, name, 260) and name.value.lower() == 'user32.dll')
    ch = 'W' if user32.IsWindowUnicode(hwnd) else 'A'
    fn = remote_exports(h, u, ('GetWindowLong' + ch, 'SetWindowLong' + ch))
    mem = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)        # commit+reserve, PAGE_EXECUTE_READWRITE
    if not mem:
        raise OSError(f'VirtualAllocEx: error {ctypes.get_last_error()}')
    thunk, stub = mouse_code(mem, hwnd, base + APP_PTR, fn['GetWindowLong' + ch], fn['SetWindowLong' + ch], scale)
    wr(h, mem + 0x10, thunk)
    wr(h, mem + 0x80, stub)
    th = k32.CreateRemoteThread(h, None, 0, mem + 0x80, None, 0, None)
    if not th:
        raise OSError(f'CreateRemoteThread: error {ctypes.get_last_error()}')
    k32.WaitForSingleObject(th, 5000)
    old = wt.DWORD()
    k32.GetExitCodeThread(th, ctypes.byref(old))
    k32.CloseHandle(th)
    log(f'mouse: window {hwnd:#x} subclassed ({ch}), old WndProc {old.value:#x}' if old.value else 'mouse: subclassing FAILED')
    return True


class PMC(ctypes.Structure):            # PROCESS_MEMORY_COUNTERS_EX
    _fields_ = [('cb', wt.DWORD), ('PageFaultCount', wt.DWORD)] + [(n, ctypes.c_size_t) for n in (
        'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage',
        'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]


class MBI(ctypes.Structure):            # MEMORY_BASIC_INFORMATION
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p), ('AllocationProtect', wt.DWORD),
                ('PartitionId', wt.WORD), ('RegionSize', ctypes.c_size_t), ('State', wt.DWORD), ('Protect', wt.DWORD),
                ('Type', wt.DWORD)]


def memory(h):
    """How close the 32-bit game is to its 4 GB limit; '' once the process is gone."""
    pmc = PMC(cb=ctypes.sizeof(PMC))
    k32.K32GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
    top, addr, used, largest, mbi = 0xffff0000, 0x10000, 0, 0, MBI()
    while addr < top and k32.VirtualQueryEx(h, addr, ctypes.byref(mbi), ctypes.sizeof(mbi)):
        size = min(mbi.RegionSize, top - addr)
        if mbi.State == 0x10000:        # MEM_FREE
            largest = max(largest, size)
        else:
            used += size
        addr = (mbi.BaseAddress or 0) + mbi.RegionSize
    if not used:
        return ''
    return (f'private {pmc.PrivateUsage >> 20} MB, address space {used >> 20} of 4096 MB, '
            f'largest free block {largest >> 20} MB')


def keep_scaled(h, pid, base, scale, alive, log):
    """Shrink the UI size after every mode set (the ortho matrix matching the size marks a finished one) so that
    one UI unit is exactly `scale` pixels; a last partial unit hangs over the right and bottom edges.
    Also logs memory use every 5 minutes; returns the last sample (at most 10 s before the game went away)."""
    ui = full = ortho = None
    hooked = False
    mem, sampled, logged = '', 0.0, time.time()
    while alive():
        try:
            app = u32(h, base + APP_PTR)
            if app:
                size = struct.unpack('<ii', rd(h, app + SIZE_OFF, 8))
                m00 = struct.unpack('<f', rd(h, app + ORTHO_OFF, 4))[0]
                # ponytail: a mode set to exactly the current UI size (3840x2160 at 2 -> 1920x1080) looks like our own
                # state and is missed; compare with the window's client size when mode switching gets supported
                fresh = size[0] > 0 and size != ui and abs(m00 * size[0] - 2) < 1e-3
                if fresh:
                    full, ui = size, (math.ceil(size[0] / scale), math.ceil(size[1] / scale))
                    ortho = (2.0 * scale / full[0], -2.0 * scale / full[1])
                    wr(h, app + SIZE_OFF, struct.pack('<ii', *ui))
                    log(f'UI {full[0]}x{full[1]} -> {ui[0]}x{ui[1]}'
                        + (' (under 1024x768: some screens will not fit)' if ui[0] < 1024 or ui[1] < 768 else ''))
                if fresh or (size == ui and abs(m00 / ortho[0] - 1) > 1e-4):
                    wr(h, app + ORTHO_OFF, struct.pack('<f', ortho[0]))
                    wr(h, app + ORTHO_OFF + 20, struct.pack('<f', ortho[1]))
                if ui and struct.unpack('<ii', rd(h, base + VIEWPORT_WH, 8)) == full:
                    wr(h, base + VIEWPORT_WH, struct.pack('<ii', *ui))
                if ui and not hooked:
                    hooked = hook_mouse(h, pid, base, scale, log)
            now = time.time()
            if now - sampled > 10:
                mem, sampled = memory(h) or mem, now
                if now - logged > 300:
                    log('memory: ' + mem)
                    logged = now
        except OSError:
            time.sleep(0.5)             # reads start failing a moment before an exiting process is signalled
            if alive():
                raise
        time.sleep(0.02 if hooked else 0)   # spin until the first mode set is caught, then just watch
    return mem


def resume(pid):
    """Popen keeps the main thread handle private, so resume every thread of the process."""
    class THREADENTRY32(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ThreadID', wt.DWORD),
                    ('th32OwnerProcessID', wt.DWORD), ('tpBasePri', ctypes.c_long),
                    ('tpDeltaPri', ctypes.c_long), ('dwFlags', wt.DWORD)]
    snap = k32.CreateToolhelp32Snapshot(0x4, 0)                    # TH32CS_SNAPTHREAD
    te = THREADENTRY32(dwSize=ctypes.sizeof(THREADENTRY32))
    ok = k32.Thread32First(snap, ctypes.byref(te))
    while ok:
        if te.th32OwnerProcessID == pid:
            th = k32.OpenThread(0x2, False, te.th32ThreadID)       # THREAD_SUSPEND_RESUME
            if th:
                k32.ResumeThread(th)
                k32.CloseHandle(th)
        ok = k32.Thread32Next(snap, ctypes.byref(te))
    k32.CloseHandle(snap)


def check(here):
    data = open(os.path.join(here, 'CivilizationV_DX11.exe'), 'rb').read()
    all_blobs = list(blobs(data))
    assert len(all_blobs) > 1000 and all(dxbc_checksum(b) == b[4:20] for _, b in all_blobs), 'checksum algorithm'
    k32.VirtualAlloc.restype = ctypes.c_void_p
    k32.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
    assert ctypes.sizeof(ctypes.c_void_p) == 8, 'the mouse test runs the thunk code natively: 64-bit Python only'
    ui = [b for _, b in all_blobs if patch_clip(b, 2)]
    for scale in (2, 3, 1.5):
        for smooth in (False, True)[:1 + bool(uismooth)]:
            done = new_shaders(all_blobs, scale, smooth)
            assert done and all(len(p) == len(b) and p != b and dxbc_checksum(p) == p[4:20]
                                for (_, p), b in zip(done, ui)), 'UI shaders'
        thunk, stub = mouse_code(0x10000000, 0x1234, 0x20000000, 0x30000000, 0x30000010, scale)
        end = len(thunk) - 6            # every skip must land on the final jmp [old WndProc]
        assert len(thunk) <= 0x70 and thunk[end:end + 2] == b'\xff\x25' and len(stub) <= 0x80, 'mouse thunk layout'
        assert all(thunk[at] in (0x74, 0x77) and at + 2 + thunk[at + 1] == end for at in (0x0c, 0x11, 0x26)), 'jumps'
        code = scale_lparam(scale) + b'\xc3'            # same encoding in 64-bit mode, where lParam arrives in ecx
        fn = k32.VirtualAlloc(None, 0x1000, 0x3000, 0x40)
        ctypes.memmove(fn, code, len(code))
        divide = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_uint32)(fn)
        for x in range(-64, 4400):
            y = 4335 - x
            got = struct.unpack('<hh', struct.pack('<I', divide((y & 0xffff) << 16 | x & 0xffff)))
            for g, v in zip(got, (x, y)):               # exact inside the window, at most one unit lower left of / above it
                assert -(v < 0) <= g - math.floor(v / scale) <= 0, f'mouse {x},{y} / {scale} -> {got}'
    print(f'ok: {len(all_blobs)} shaders, {len(ui)} UI pixel shaders'
          + (f', {3 * len(uismooth.GROUPS)} of them replaced when smooth' if uismooth else ', civ5_uismooth.py is missing')
          + f'; settings {read_config(here, print)}; slider ' + ('fits' if options_screen(here, print) else 'NOT added'))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    if sys.argv[1:] == ['--check']:
        return check(here)
    logf = open(os.path.join(here, 'civ5_uiscale.log'), 'a', encoding='utf-8')
    log = lambda s: (logf.write(time.strftime('%H:%M:%S ') + s + '\n'), logf.flush())
    cmd = sys.argv[1:] or [os.path.join(here, 'CivilizationV_DX11.exe')]
    data = userdata_file()
    try:                        # the slider in the game's options was moved: its value goes into the ini
        wanted = userdata(data, "DELETE FROM SimpleValues WHERE Name = 'Wanted' RETURNING Value")
        if wanted:
            write_config(here, 'scale', float(wanted[0]))
            log(f'slider: scale = {wanted[0]}')
    except Exception as e:
        log(f'slider not read: {e!r}')
    config = read_config(here, log)
    scale, smooth = config['scale'], bool(config['smooth'] and uismooth)
    log(f'launch: {cmd}, scale {scale:g}, ' + ('smooth' if smooth else 'not smooth' if uismooth else 'civ5_uismooth.py is missing'))
    env = dict(os.environ)
    env.setdefault('SteamAppId', '8930')   # when started outside Steam, keep steam_api from relaunching via Steam
    env.setdefault('SteamGameId', '8930')
    proc = subprocess.Popen(cmd, cwd=os.path.dirname(cmd[0]) or None, env=env, creationflags=0x4)  # CREATE_SUSPENDED
    h, base, patched = int(proc._handle), 0, False
    try:
        if scale == 1:
            log('scale 1, starting unpatched')
        elif os.path.basename(cmd[0]).lower() != 'civilizationv_dx11.exe':
            log('not the DX11 exe, starting unpatched')
        else:
            base = image_base(h)
            if rd(h, base + GET_SCREEN_SIZE, 5) != b'\xa1' + struct.pack('<I', base + APP_PTR):
                log('unknown exe version, starting unpatched')
            else:
                patched = patch_shaders(h, base, scale, smooth)
                log(f'shaders patched, base {base:#x}' if patched else 'unexpected shaders, starting unpatched')
    except Exception as e:
        log(f'patch failed: {e!r}')
    try:
        use_fonts(here, scale if patched else 1)
        add_slider(here, log)
        userdata(data, "INSERT OR REPLACE INTO SimpleValues VALUES ('Scale', ?)", scale if patched else 1)
    except Exception as e:
        log(f'UI_4K not updated: {e!r}')
    finally:                    # never leave the game suspended
        resume(proc.pid)
    mem = ''
    try:
        if patched:
            mem = keep_scaled(h, proc.pid, base, scale, lambda: proc.poll() is None, log)
    except Exception as e:
        log(f'scaling stopped: {e!r}')
    log(f'game exited, code {proc.wait() & M32:#x}' + (f'; last memory: {mem}' if mem else ''))


if __name__ == '__main__':
    main()
