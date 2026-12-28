#include "gui_host.h"

#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/Xatom.h>
#include <X11/keysym.h>
#include <X11/Xft/Xft.h>
#include <fontconfig/fontconfig.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <unistd.h>

static Display *g_dpy;
static int g_screen;
static Window g_win;
static Pixmap g_buf;
static GC g_gc;
static XftDraw *g_xftdraw;
static Visual *g_visual;
static Colormap g_cmap;
static int g_w = 1280;
static int g_h = 800;
static int g_depth;
static Atom g_wm_delete;
static XftFont *g_sans[3];
static XftFont *g_mono[3];
static XftFont *g_fallback[24];
static int g_fallback_n;
static int g_fallback_px[24];
static FcChar32 g_fallback_cp[24];
static int32_t g_ev_a;
static int32_t g_ev_b;
static int32_t g_ev_c;
static int g_clip_on;

static int font_slot(int size) {
    if (size <= 12) {
        return 0;
    }
    if (size <= 15) {
        return 1;
    }
    return 2;
}

static XftFont *pick_font(int size, int mono) {
    int slot = font_slot(size);
    XftFont **bank = mono ? g_mono : g_sans;
    if (bank[slot]) {
        return bank[slot];
    }
    const char *name = mono ? "DejaVu Sans Mono" : "DejaVu Sans";
    int px = slot == 0 ? 12 : (slot == 1 ? 14 : 16);
    bank[slot] = XftFontOpen(g_dpy, g_screen, XFT_FAMILY, XftTypeString, name, XFT_PIXEL_SIZE, XftTypeInteger, px, NULL);
    if (!bank[slot]) {
        bank[slot] = XftFontOpen(g_dpy, g_screen, XFT_FAMILY, XftTypeString, "sans", XFT_PIXEL_SIZE, XftTypeInteger, px, NULL);
    }
    return bank[slot];
}

static void ensure_buffer(void) {
    if (!g_dpy) {
        return;
    }
    if (g_buf) {
        XFreePixmap(g_dpy, g_buf);
        g_buf = 0;
    }
    if (g_xftdraw) {
        XftDrawDestroy(g_xftdraw);
        g_xftdraw = NULL;
    }
    g_buf = XCreatePixmap(g_dpy, g_win, (unsigned)g_w, (unsigned)g_h, (unsigned)g_depth);
    g_xftdraw = XftDrawCreate(g_dpy, g_buf, g_visual, g_cmap);
}

static unsigned long rgb_pixel(uint32_t rgb) {
    return ((unsigned long)((rgb >> 16) & 0xff) << 16) | ((unsigned long)((rgb >> 8) & 0xff) << 8) | (unsigned long)(rgb & 0xff);
}

int drishti_gui_open(const uint8_t *title, size_t title_len, int32_t w, int32_t h) {
    g_dpy = XOpenDisplay(NULL);
    if (!g_dpy) {
        return 0;
    }
    g_screen = DefaultScreen(g_dpy);
    g_visual = DefaultVisual(g_dpy, g_screen);
    g_cmap = DefaultColormap(g_dpy, g_screen);
    g_depth = DefaultDepth(g_dpy, g_screen);
    g_w = w > 320 ? w : 1280;
    g_h = h > 240 ? h : 800;
    {
        int sw = DisplayWidth(g_dpy, g_screen);
        int sh = DisplayHeight(g_dpy, g_screen);
        int max_w = sw * 9 / 10;
        int max_h = sh * 9 / 10;
        if (max_w < 320) {
            max_w = sw > 0 ? sw : 320;
        }
        if (max_h < 240) {
            max_h = sh > 0 ? sh : 240;
        }
        if (g_w > max_w) {
            g_w = max_w;
        }
        if (g_h > max_h) {
            g_h = max_h;
        }
    }
    int pos_x = (DisplayWidth(g_dpy, g_screen) - g_w) / 2;
    int pos_y = (DisplayHeight(g_dpy, g_screen) - g_h) / 2;
    if (pos_x < 0) {
        pos_x = 0;
    }
    if (pos_y < 0) {
        pos_y = 0;
    }
    XSetWindowAttributes swa;
    memset(&swa, 0, sizeof(swa));
    swa.event_mask = ExposureMask | KeyPressMask | ButtonPressMask | StructureNotifyMask | PointerMotionMask | LeaveWindowMask;
    swa.background_pixel = BlackPixel(g_dpy, g_screen);
    g_win = XCreateWindow(
        g_dpy,
        RootWindow(g_dpy, g_screen),
        pos_x,
        pos_y,
        (unsigned)g_w,
        (unsigned)g_h,
        0,
        g_depth,
        InputOutput,
        g_visual,
        CWEventMask | CWBackPixel,
        &swa
    );
    char name[256];
    size_t n = title_len < sizeof(name) - 1 ? title_len : sizeof(name) - 1;
    if (title && n > 0) {
        memcpy(name, title, n);
    } else {
        memcpy(name, "Drishti", 7);
        n = 7;
    }
    name[n] = 0;
    XStoreName(g_dpy, g_win, name);
    g_wm_delete = XInternAtom(g_dpy, "WM_DELETE_WINDOW", False);
    XSetWMProtocols(g_dpy, g_win, &g_wm_delete, 1);
    g_gc = XCreateGC(g_dpy, g_win, 0, NULL);
    ensure_buffer();
    XMapRaised(g_dpy, g_win);
    XFlush(g_dpy);
    return 1;
}

void drishti_gui_close(void) {
    if (!g_dpy) {
        return;
    }
    for (int i = 0; i < 3; i++) {
        if (g_sans[i]) {
            XftFontClose(g_dpy, g_sans[i]);
            g_sans[i] = NULL;
        }
        if (g_mono[i]) {
            XftFontClose(g_dpy, g_mono[i]);
            g_mono[i] = NULL;
        }
    }
    for (int i = 0; i < g_fallback_n; i++) {
        if (g_fallback[i]) {
            XftFontClose(g_dpy, g_fallback[i]);
            g_fallback[i] = NULL;
        }
    }
    g_fallback_n = 0;
    if (g_xftdraw) {
        XftDrawDestroy(g_xftdraw);
        g_xftdraw = NULL;
    }
    if (g_buf) {
        XFreePixmap(g_dpy, g_buf);
        g_buf = 0;
    }
    if (g_gc) {
        XFreeGC(g_dpy, g_gc);
        g_gc = 0;
    }
    if (g_win) {
        XDestroyWindow(g_dpy, g_win);
        g_win = 0;
    }
    XCloseDisplay(g_dpy);
    g_dpy = NULL;
}

int32_t drishti_gui_width(void) {
    return g_w;
}

int32_t drishti_gui_height(void) {
    return g_h;
}

static int32_t map_key(XKeyEvent *kev) {
    KeySym ks = XLookupKeysym(kev, 0);
    if (ks == XK_Up) {
        return DRISHTI_KEY_UP;
    }
    if (ks == XK_Down) {
        return DRISHTI_KEY_DOWN;
    }
    if (ks == XK_Left) {
        return DRISHTI_KEY_LEFT;
    }
    if (ks == XK_Right) {
        return DRISHTI_KEY_RIGHT;
    }
    if (ks == XK_Return || ks == XK_KP_Enter) {
        return DRISHTI_KEY_ENTER;
    }
    if (ks == XK_BackSpace) {
        return DRISHTI_KEY_BACKSPACE;
    }
    if (ks == XK_Tab) {
        return DRISHTI_KEY_TAB;
    }
    if (ks == XK_Escape) {
        return DRISHTI_KEY_ESCAPE;
    }
    if (ks == XK_Page_Up) {
        return DRISHTI_KEY_PAGE_UP;
    }
    if (ks == XK_Page_Down) {
        return DRISHTI_KEY_PAGE_DOWN;
    }
    if (ks == XK_Home) {
        return DRISHTI_KEY_HOME;
    }
    if (ks == XK_End) {
        return DRISHTI_KEY_END;
    }
    char buf[8];
    int n = XLookupString(kev, buf, (int)sizeof(buf), NULL, NULL);
    if (n == 1) {
        unsigned char c = (unsigned char)buf[0];
        if (c >= 32 && c < 127) {
            return (int32_t)c;
        }
    }
    if (ks >= 32 && ks < 127) {
        return (int32_t)ks;
    }
    return 0;
}

int32_t drishti_gui_poll(int32_t timeout_ms) {
    g_ev_a = 0;
    g_ev_b = 0;
    g_ev_c = 0;
    if (!g_dpy) {
        return DRISHTI_EV_QUIT;
    }
    if (!XPending(g_dpy)) {
        int fd = ConnectionNumber(g_dpy);
        fd_set fds;
        FD_ZERO(&fds);
        FD_SET(fd, &fds);
        struct timeval tv;
        tv.tv_sec = timeout_ms / 1000;
        tv.tv_usec = (timeout_ms % 1000) * 1000;
        select(fd + 1, &fds, NULL, NULL, &tv);
        if (!XPending(g_dpy)) {
            return DRISHTI_EV_NONE;
        }
    }
    XEvent ev;
    XNextEvent(g_dpy, &ev);
    if (ev.type == ClientMessage && (Atom)ev.xclient.data.l[0] == g_wm_delete) {
        return DRISHTI_EV_QUIT;
    }
    if (ev.type == ConfigureNotify) {
        int nw = ev.xconfigure.width;
        int nh = ev.xconfigure.height;
        if (nw > 0 && nh > 0 && (nw != g_w || nh != g_h)) {
            g_w = nw;
            g_h = nh;
            ensure_buffer();
            g_ev_a = g_w;
            g_ev_b = g_h;
            return DRISHTI_EV_RESIZE;
        }
        return DRISHTI_EV_NONE;
    }
    if (ev.type == KeyPress) {
        int32_t key = map_key(&ev.xkey);
        if (key == 0) {
            return DRISHTI_EV_NONE;
        }
        g_ev_a = key;
        g_ev_b = (ev.xkey.state & ShiftMask) ? 1 : 0;
        g_ev_c = (ev.xkey.state & ControlMask) ? 1 : 0;
        return DRISHTI_EV_KEY;
    }
    if (ev.type == ButtonPress) {
        g_ev_a = ev.xbutton.x;
        g_ev_b = ev.xbutton.y;
        if (ev.xbutton.button == Button1) {
            g_ev_c = 1;
            return DRISHTI_EV_CLICK;
        }
        if (ev.xbutton.button == Button4) {
            g_ev_c = (ev.xbutton.state & ShiftMask) ? -30 : -3;
            return DRISHTI_EV_SCROLL;
        }
        if (ev.xbutton.button == Button5) {
            g_ev_c = 3;
            if (ev.xbutton.state & ShiftMask) {
                g_ev_c = 30;
            }
            return DRISHTI_EV_SCROLL;
        }
        if (ev.xbutton.button == 6) {
            g_ev_c = -30;
            return DRISHTI_EV_SCROLL;
        }
        if (ev.xbutton.button == 7) {
            g_ev_c = 30;
            return DRISHTI_EV_SCROLL;
        }
        return DRISHTI_EV_NONE;
    }
    if (ev.type == MotionNotify) {
        g_ev_a = ev.xmotion.x;
        g_ev_b = ev.xmotion.y;
        return DRISHTI_EV_MOVE;
    }
    if (ev.type == LeaveNotify) {
        g_ev_a = -1;
        g_ev_b = -1;
        return DRISHTI_EV_MOVE;
    }
    if (ev.type == Expose) {
        return DRISHTI_EV_RESIZE;
    }
    return DRISHTI_EV_NONE;
}

int32_t drishti_gui_event_a(void) {
    return g_ev_a;
}

int32_t drishti_gui_event_b(void) {
    return g_ev_b;
}

int32_t drishti_gui_event_c(void) {
    return g_ev_c;
}

void drishti_gui_begin(void) {
    if (!g_dpy || !g_buf) {
        return;
    }
    g_clip_on = 0;
    XSetClipMask(g_dpy, g_gc, None);
    if (g_xftdraw) {
        XftDrawSetClip(g_xftdraw, NULL);
    }
    XSetForeground(g_dpy, g_gc, rgb_pixel(0x0d1117));
    XFillRectangle(g_dpy, g_buf, g_gc, 0, 0, (unsigned)g_w, (unsigned)g_h);
}

void drishti_gui_fill(int32_t x, int32_t y, int32_t w, int32_t h, uint32_t rgb) {
    if (!g_dpy || !g_buf || w <= 0 || h <= 0) {
        return;
    }
    XSetForeground(g_dpy, g_gc, rgb_pixel(rgb));
    XFillRectangle(g_dpy, g_buf, g_gc, x, y, (unsigned)w, (unsigned)h);
}

void drishti_gui_round_fill(int32_t x, int32_t y, int32_t w, int32_t h, int32_t r, uint32_t rgb) {
    if (!g_dpy || !g_buf || w <= 0 || h <= 0) {
        return;
    }
    if (r < 1) {
        drishti_gui_fill(x, y, w, h, rgb);
        return;
    }
    if (r * 2 > w) {
        r = w / 2;
    }
    if (r * 2 > h) {
        r = h / 2;
    }
    XSetForeground(g_dpy, g_gc, rgb_pixel(rgb));
    XFillRectangle(g_dpy, g_buf, g_gc, x + r, y, (unsigned)(w - 2 * r), (unsigned)h);
    XFillRectangle(g_dpy, g_buf, g_gc, x, y + r, (unsigned)w, (unsigned)(h - 2 * r));
    XFillArc(g_dpy, g_buf, g_gc, x, y, (unsigned)(2 * r), (unsigned)(2 * r), 90 * 64, 90 * 64);
    XFillArc(g_dpy, g_buf, g_gc, x + w - 2 * r, y, (unsigned)(2 * r), (unsigned)(2 * r), 0, 90 * 64);
    XFillArc(g_dpy, g_buf, g_gc, x, y + h - 2 * r, (unsigned)(2 * r), (unsigned)(2 * r), 180 * 64, 90 * 64);
    XFillArc(g_dpy, g_buf, g_gc, x + w - 2 * r, y + h - 2 * r, (unsigned)(2 * r), (unsigned)(2 * r), 270 * 64, 90 * 64);
}

void drishti_gui_clip(int32_t x, int32_t y, int32_t w, int32_t h) {
    if (!g_dpy) {
        return;
    }
    XRectangle r;
    r.x = (short)x;
    r.y = (short)y;
    r.width = (unsigned short)(w < 0 ? 0 : w);
    r.height = (unsigned short)(h < 0 ? 0 : h);
    XSetClipRectangles(g_dpy, g_gc, 0, 0, &r, 1, Unsorted);
    if (g_xftdraw) {
        Region region = XCreateRegion();
        XUnionRectWithRegion(&r, region, region);
        XftDrawSetClip(g_xftdraw, region);
        XDestroyRegion(region);
    }
    g_clip_on = 1;
}

void drishti_gui_unclip(void) {
    if (!g_dpy) {
        return;
    }
    XSetClipMask(g_dpy, g_gc, None);
    if (g_xftdraw) {
        XftDrawSetClip(g_xftdraw, NULL);
    }
    g_clip_on = 0;
}

static int utf8_decode(const uint8_t *s, size_t n, size_t i, FcChar32 *cp, size_t *step) {
    if (i >= n) {
        return 0;
    }
    uint8_t b = s[i];
    if (b < 0x80) {
        *cp = b;
        *step = 1;
        return 1;
    }
    if ((b & 0xe0) == 0xc0 && i + 1 < n) {
        *cp = ((FcChar32)(b & 0x1f) << 6) | (s[i + 1] & 0x3f);
        *step = 2;
        return 1;
    }
    if ((b & 0xf0) == 0xe0 && i + 2 < n) {
        *cp = ((FcChar32)(b & 0x0f) << 12) | ((FcChar32)(s[i + 1] & 0x3f) << 6) | (s[i + 2] & 0x3f);
        *step = 3;
        return 1;
    }
    if ((b & 0xf8) == 0xf0 && i + 3 < n) {
        *cp = ((FcChar32)(b & 0x07) << 18) | ((FcChar32)(s[i + 1] & 0x3f) << 12) | ((FcChar32)(s[i + 2] & 0x3f) << 6) | (s[i + 3] & 0x3f);
        *step = 4;
        return 1;
    }
    *cp = 0xfffd;
    *step = 1;
    return 1;
}

static XftFont *fallback_font(FcChar32 cp, int size, int mono) {
    int px = font_slot(size) == 0 ? 12 : (font_slot(size) == 1 ? 14 : 16);
    for (int i = 0; i < g_fallback_n; i++) {
        if (g_fallback_cp[i] == cp && g_fallback_px[i] == px && g_fallback[i] && XftCharExists(g_dpy, g_fallback[i], cp)) {
            return g_fallback[i];
        }
    }
    FcPattern *pat = FcPatternCreate();
    if (!pat) {
        return pick_font(size, mono);
    }
    FcPatternAddString(pat, FC_FAMILY, (const FcChar8 *)(mono ? "DejaVu Sans Mono" : "DejaVu Sans"));
    FcPatternAddInteger(pat, FC_PIXEL_SIZE, px);
    FcCharSet *cs = FcCharSetCreate();
    if (cs) {
        FcCharSetAddChar(cs, cp);
        FcPatternAddCharSet(pat, FC_CHARSET, cs);
        FcCharSetDestroy(cs);
    }
    FcConfigSubstitute(NULL, pat, FcMatchPattern);
    FcDefaultSubstitute(pat);
    FcResult result;
    FcFontSet *set = FcFontSort(NULL, pat, FcTrue, NULL, &result);
    XftFont *font = NULL;
    if (set) {
        for (int i = 0; i < set->nfont; i++) {
            FcChar8 *family = NULL;
            if (FcPatternGetString(set->fonts[i], FC_FAMILY, 0, &family) != FcResultMatch || !family) {
                continue;
            }
            char name[256];
            snprintf(name, sizeof(name), "%s:pixelsize=%d", (const char *)family, px);
            font = XftFontOpenName(g_dpy, g_screen, name);
            if (font && XftCharExists(g_dpy, font, cp)) {
                break;
            }
            if (font) {
                XftFontClose(g_dpy, font);
                font = NULL;
            }
        }
        FcFontSetDestroy(set);
    }
    if (!font) {
        FcPattern *match = FcFontMatch(NULL, pat, &result);
        if (match) {
            font = XftFontOpenPattern(g_dpy, match);
            if (!font) {
                FcPatternDestroy(match);
            }
        }
    }
    FcPatternDestroy(pat);
    if (!font) {
        return pick_font(size, mono);
    }
    if (g_fallback_n < 24) {
        g_fallback[g_fallback_n] = font;
        g_fallback_px[g_fallback_n] = px;
        g_fallback_cp[g_fallback_n] = cp;
        g_fallback_n++;
    }
    return font;
}

static XftFont *font_for_cp(XftFont *base, FcChar32 cp, int size, int mono) {
    if (base && XftCharExists(g_dpy, base, cp)) {
        return base;
    }
    return fallback_font(cp, size, mono);
}

void drishti_gui_text(int32_t x, int32_t y, const uint8_t *s, size_t n, uint32_t rgb, int32_t size, int32_t mono) {
    if (!g_dpy || !g_xftdraw || !s || n == 0) {
        return;
    }
    XftFont *base = pick_font(size, mono);
    if (!base) {
        return;
    }
    XftColor color;
    XRenderColor rc;
    rc.red = (unsigned short)(((rgb >> 16) & 0xff) * 257);
    rc.green = (unsigned short)(((rgb >> 8) & 0xff) * 257);
    rc.blue = (unsigned short)((rgb & 0xff) * 257);
    rc.alpha = 0xffff;
    if (!XftColorAllocValue(g_dpy, g_visual, g_cmap, &rc, &color)) {
        return;
    }
    size_t i = 0;
    int pen = x;
    while (i < n) {
        FcChar32 cp = 0;
        size_t step = 1;
        utf8_decode(s, n, i, &cp, &step);
        size_t run = step;
        XftFont *font = font_for_cp(base, cp, size, mono);
        while (i + run < n) {
            FcChar32 next = 0;
            size_t nstep = 1;
            utf8_decode(s, n, i + run, &next, &nstep);
            if (font_for_cp(base, next, size, mono) != font) {
                break;
            }
            run += nstep;
        }
        XftDrawStringUtf8(g_xftdraw, &color, font, pen, y + font->ascent, (const FcChar8 *)(s + i), (int)run);
        XGlyphInfo ext;
        XftTextExtentsUtf8(g_dpy, font, (const FcChar8 *)(s + i), (int)run, &ext);
        pen += ext.xOff;
        i += run;
    }
    XftColorFree(g_dpy, g_visual, g_cmap, &color);
}

int32_t drishti_gui_text_width(const uint8_t *s, size_t n, int32_t size, int32_t mono) {
    if (!g_dpy || !s || n == 0) {
        return 0;
    }
    XftFont *base = pick_font(size, mono);
    if (!base) {
        return (int32_t)n * 8;
    }
    size_t i = 0;
    int width = 0;
    while (i < n) {
        FcChar32 cp = 0;
        size_t step = 1;
        utf8_decode(s, n, i, &cp, &step);
        size_t run = step;
        XftFont *font = font_for_cp(base, cp, size, mono);
        while (i + run < n) {
            FcChar32 next = 0;
            size_t nstep = 1;
            utf8_decode(s, n, i + run, &next, &nstep);
            if (font_for_cp(base, next, size, mono) != font) {
                break;
            }
            run += nstep;
        }
        XGlyphInfo ext;
        XftTextExtentsUtf8(g_dpy, font, (const FcChar8 *)(s + i), (int)run, &ext);
        width += ext.xOff;
        i += run;
    }
    return width;
}

void drishti_gui_image(int32_t x, int32_t y, int32_t dw, int32_t dh, const uint8_t *rgba, size_t nbytes, int32_t sw, int32_t sh) {
    if (!g_dpy || !g_buf || !rgba || dw <= 0 || dh <= 0 || sw <= 0 || sh <= 0) {
        return;
    }
    if (nbytes < (size_t)sw * (size_t)sh * 4) {
        return;
    }
    XImage *img = XCreateImage(g_dpy, g_visual, (unsigned)g_depth, ZPixmap, 0, NULL, (unsigned)dw, (unsigned)dh, 32, 0);
    if (!img) {
        return;
    }
    img->data = (char *)calloc((size_t)img->bytes_per_line, (size_t)dh);
    if (!img->data) {
        img->f.destroy_image = NULL;
        XFree(img);
        return;
    }
    for (int dy = 0; dy < dh; dy++) {
        int sy = dy * sh / dh;
        if (sy >= sh) {
            sy = sh - 1;
        }
        for (int dx = 0; dx < dw; dx++) {
            int sx = dx * sw / dw;
            if (sx >= sw) {
                sx = sw - 1;
            }
            const uint8_t *p = rgba + ((size_t)sy * (size_t)sw + (size_t)sx) * 4;
            unsigned a = p[3];
            unsigned r = p[0];
            unsigned g = p[1];
            unsigned b = p[2];
            if (a < 255) {
                unsigned bg = ((dx / 8) + (dy / 8)) & 1 ? 0x2a : 0x1c;
                r = (r * a + bg * (255 - a)) / 255;
                g = (g * a + bg * (255 - a)) / 255;
                b = (b * a + bg * (255 - a)) / 255;
            }
            unsigned long pix = ((unsigned long)r << 16) | ((unsigned long)g << 8) | (unsigned long)b;
            XPutPixel(img, dx, dy, pix);
        }
    }
    XPutImage(g_dpy, g_buf, g_gc, img, 0, 0, x, y, (unsigned)dw, (unsigned)dh);
    XDestroyImage(img);
}

void drishti_gui_present(void) {
    if (!g_dpy || !g_buf) {
        return;
    }
    XCopyArea(g_dpy, g_buf, g_win, g_gc, 0, 0, (unsigned)g_w, (unsigned)g_h, 0, 0);
    XFlush(g_dpy);
}

uint64_t drishti_gui_rss_bytes(void) {
    FILE *f = fopen("/proc/self/statm", "r");
    if (!f) {
        return 0;
    }
    unsigned long size = 0;
    unsigned long rss = 0;
    int n = fscanf(f, "%lu %lu", &size, &rss);
    fclose(f);
    if (n != 2) {
        return 0;
    }
    long pagesz = sysconf(_SC_PAGESIZE);
    if (pagesz <= 0) {
        pagesz = 4096;
    }
    return (uint64_t)rss * (uint64_t)pagesz;
}

uint32_t drishti_gui_cpu_centi(void) {
    return 0;
}
