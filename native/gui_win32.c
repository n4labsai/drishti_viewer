#include "gui_host.h"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <psapi.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static HWND g_hwnd;
static HDC g_memdc;
static HBITMAP g_bmp;
static HBITMAP g_oldbmp;
static HFONT g_sans[3];
static HFONT g_mono[3];
static int g_w = 1280;
static int g_h = 800;
static int32_t g_ev_a;
static int32_t g_ev_b;
static int32_t g_ev_c;
static int32_t g_pending;
static int g_quit;
static ULARGE_INTEGER g_prev_cpu;
static ULARGE_INTEGER g_prev_wall;

static int font_slot(int size) {
    if (size <= 12) return 0;
    if (size <= 15) return 1;
    return 2;
}

static HFONT pick_font(int size, int mono) {
    int slot = font_slot(size);
    HFONT *bank = mono ? g_mono : g_sans;
    if (bank[slot]) return bank[slot];
    int px = slot == 0 ? 12 : (slot == 1 ? 14 : 16);
    bank[slot] = CreateFontA(
        -px, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE,
        DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
        CLEARTYPE_QUALITY, mono ? FIXED_PITCH | FF_MODERN : DEFAULT_PITCH | FF_SWISS,
        mono ? "Consolas" : "Segoe UI"
    );
    return bank[slot];
}

static COLORREF rgb_ref(uint32_t rgb) {
    return RGB((rgb >> 16) & 0xff, (rgb >> 8) & 0xff, rgb & 0xff);
}

static void ensure_buffer(void) {
    HDC hdc = GetDC(g_hwnd);
    if (g_memdc) {
        SelectObject(g_memdc, g_oldbmp);
        DeleteObject(g_bmp);
        DeleteDC(g_memdc);
    }
    g_memdc = CreateCompatibleDC(hdc);
    g_bmp = CreateCompatibleBitmap(hdc, g_w, g_h);
    g_oldbmp = (HBITMAP)SelectObject(g_memdc, g_bmp);
    ReleaseDC(g_hwnd, hdc);
}

static int32_t map_key(WPARAM vk) {
    if (vk == VK_UP) return DRISHTI_KEY_UP;
    if (vk == VK_DOWN) return DRISHTI_KEY_DOWN;
    if (vk == VK_LEFT) return DRISHTI_KEY_LEFT;
    if (vk == VK_RIGHT) return DRISHTI_KEY_RIGHT;
    if (vk == VK_RETURN) return DRISHTI_KEY_ENTER;
    if (vk == VK_BACK) return DRISHTI_KEY_BACKSPACE;
    if (vk == VK_TAB) return DRISHTI_KEY_TAB;
    if (vk == VK_ESCAPE) return DRISHTI_KEY_ESCAPE;
    if (vk == VK_PRIOR) return DRISHTI_KEY_PAGE_UP;
    if (vk == VK_NEXT) return DRISHTI_KEY_PAGE_DOWN;
    if (vk == VK_HOME) return DRISHTI_KEY_HOME;
    if (vk == VK_END) return DRISHTI_KEY_END;
    if (vk >= 32 && vk < 127) return (int32_t)vk;
    return 0;
}

static LRESULT CALLBACK wndproc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_CLOSE:
        g_quit = 1;
        g_pending = DRISHTI_EV_QUIT;
        return 0;
    case WM_SIZE:
        if (wp != SIZE_MINIMIZED) {
            int nw = LOWORD(lp);
            int nh = HIWORD(lp);
            if (nw > 0 && nh > 0 && (nw != g_w || nh != g_h)) {
                g_w = nw;
                g_h = nh;
                ensure_buffer();
                g_pending = DRISHTI_EV_RESIZE;
                g_ev_a = g_w;
                g_ev_b = g_h;
            }
        }
        return 0;
    case WM_KEYDOWN:
        {
            int32_t key = map_key(wp);
            if (key) {
                g_pending = DRISHTI_EV_KEY;
                g_ev_a = key;
                g_ev_b = (GetKeyState(VK_SHIFT) & 0x8000) ? 1 : 0;
                g_ev_c = (GetKeyState(VK_CONTROL) & 0x8000) ? 1 : 0;
            }
        }
        return 0;
    case WM_CHAR:
        if (wp >= 32 && wp < 127) {
            g_pending = DRISHTI_EV_KEY;
            g_ev_a = (int32_t)wp;
            g_ev_b = (GetKeyState(VK_SHIFT) & 0x8000) ? 1 : 0;
            g_ev_c = (GetKeyState(VK_CONTROL) & 0x8000) ? 1 : 0;
        }
        return 0;
    case WM_LBUTTONDOWN:
        g_pending = DRISHTI_EV_CLICK;
        g_ev_a = (int32_t)(short)LOWORD(lp);
        g_ev_b = (int32_t)(short)HIWORD(lp);
        g_ev_c = 1;
        return 0;
    case WM_MOUSEMOVE:
        g_pending = DRISHTI_EV_MOVE;
        g_ev_a = (int32_t)(short)LOWORD(lp);
        g_ev_b = (int32_t)(short)HIWORD(lp);
        return 0;
    case WM_MOUSEWHEEL:
        {
            POINT pt;
            pt.x = (short)LOWORD(lp);
            pt.y = (short)HIWORD(lp);
            ScreenToClient(hwnd, &pt);
            g_pending = DRISHTI_EV_SCROLL;
            g_ev_a = pt.x;
            g_ev_b = pt.y;
            int delta = GET_WHEEL_DELTA_WPARAM(wp);
            int shift = (GetKeyState(VK_SHIFT) & 0x8000) ? 1 : 0;
            if (shift) {
                g_ev_c = delta > 0 ? -30 : 30;
            } else {
                g_ev_c = delta > 0 ? -3 : 3;
            }
        }
        return 0;
    case WM_PAINT:
        {
            PAINTSTRUCT ps;
            HDC hdc = BeginPaint(hwnd, &ps);
            if (g_memdc) {
                BitBlt(hdc, 0, 0, g_w, g_h, g_memdc, 0, 0, SRCCOPY);
            }
            EndPaint(hwnd, &ps);
        }
        return 0;
    default:
        return DefWindowProcA(hwnd, msg, wp, lp);
    }
}

int drishti_gui_open(const uint8_t *title, size_t title_len, int32_t w, int32_t h) {
    HINSTANCE inst = GetModuleHandleA(NULL);
    WNDCLASSA wc;
    memset(&wc, 0, sizeof(wc));
    wc.lpfnWndProc = wndproc;
    wc.hInstance = inst;
    wc.lpszClassName = "DrishtiGui";
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    RegisterClassA(&wc);
    g_w = w > 320 ? w : 1280;
    g_h = h > 240 ? h : 800;
    char name[256];
    size_t n = title_len < sizeof(name) - 1 ? title_len : sizeof(name) - 1;
    if (title && n) memcpy(name, title, n);
    else { memcpy(name, "Drishti", 7); n = 7; }
    name[n] = 0;
    g_hwnd = CreateWindowA("DrishtiGui", name, WS_OVERLAPPEDWINDOW | WS_VISIBLE,
                           CW_USEDEFAULT, CW_USEDEFAULT, g_w, g_h,
                           NULL, NULL, inst, NULL);
    if (!g_hwnd) return 0;
    ensure_buffer();
    FILETIME create, exit, kernel, user, now;
    GetProcessTimes(GetCurrentProcess(), &create, &exit, &kernel, &user);
    g_prev_cpu.LowPart = user.dwLowDateTime + kernel.dwLowDateTime;
    g_prev_cpu.HighPart = user.dwHighDateTime + kernel.dwHighDateTime;
    GetSystemTimeAsFileTime(&now);
    g_prev_wall.LowPart = now.dwLowDateTime;
    g_prev_wall.HighPart = now.dwHighDateTime;
    return 1;
}

void drishti_gui_close(void) {
    for (int i = 0; i < 3; i++) {
        if (g_sans[i]) { DeleteObject(g_sans[i]); g_sans[i] = NULL; }
        if (g_mono[i]) { DeleteObject(g_mono[i]); g_mono[i] = NULL; }
    }
    if (g_memdc) {
        SelectObject(g_memdc, g_oldbmp);
        DeleteObject(g_bmp);
        DeleteDC(g_memdc);
        g_memdc = NULL;
    }
    if (g_hwnd) {
        DestroyWindow(g_hwnd);
        g_hwnd = NULL;
    }
}

int32_t drishti_gui_width(void) { return g_w; }
int32_t drishti_gui_height(void) { return g_h; }

int32_t drishti_gui_poll(int32_t timeout_ms) {
    if (g_pending) {
        int32_t ev = g_pending;
        g_pending = 0;
        return ev;
    }
    DWORD wait = timeout_ms < 0 ? 0 : (DWORD)timeout_ms;
    MsgWaitForMultipleObjects(0, NULL, FALSE, wait, QS_ALLINPUT);
    MSG msg;
    while (PeekMessageA(&msg, NULL, 0, 0, PM_REMOVE)) {
        if (msg.message == WM_QUIT) {
            return DRISHTI_EV_QUIT;
        }
        TranslateMessage(&msg);
        DispatchMessageA(&msg);
        if (g_pending) {
            int32_t ev = g_pending;
            g_pending = 0;
            return ev;
        }
    }
    return g_quit ? DRISHTI_EV_QUIT : DRISHTI_EV_NONE;
}

int32_t drishti_gui_event_a(void) { return g_ev_a; }
int32_t drishti_gui_event_b(void) { return g_ev_b; }
int32_t drishti_gui_event_c(void) { return g_ev_c; }

void drishti_gui_begin(void) {
    if (!g_memdc) return;
    HBRUSH brush = CreateSolidBrush(rgb_ref(0x0d1117));
    RECT r = {0, 0, g_w, g_h};
    FillRect(g_memdc, &r, brush);
    DeleteObject(brush);
    SelectClipRgn(g_memdc, NULL);
}

void drishti_gui_fill(int32_t x, int32_t y, int32_t w, int32_t h, uint32_t rgb) {
    if (!g_memdc || w <= 0 || h <= 0) return;
    HBRUSH brush = CreateSolidBrush(rgb_ref(rgb));
    RECT r = {x, y, x + w, y + h};
    FillRect(g_memdc, &r, brush);
    DeleteObject(brush);
}

void drishti_gui_round_fill(int32_t x, int32_t y, int32_t w, int32_t h, int32_t r, uint32_t rgb) {
    if (!g_memdc || w <= 0 || h <= 0) return;
    HBRUSH brush = CreateSolidBrush(rgb_ref(rgb));
    HPEN pen = CreatePen(PS_SOLID, 1, rgb_ref(rgb));
    HGDIOBJ oldb = SelectObject(g_memdc, brush);
    HGDIOBJ oldp = SelectObject(g_memdc, pen);
    RoundRect(g_memdc, x, y, x + w, y + h, r * 2, r * 2);
    SelectObject(g_memdc, oldb);
    SelectObject(g_memdc, oldp);
    DeleteObject(brush);
    DeleteObject(pen);
}

void drishti_gui_clip(int32_t x, int32_t y, int32_t w, int32_t h) {
    if (!g_memdc) return;
    HRGN rgn = CreateRectRgn(x, y, x + w, y + h);
    SelectClipRgn(g_memdc, rgn);
    DeleteObject(rgn);
}

void drishti_gui_unclip(void) {
    if (g_memdc) SelectClipRgn(g_memdc, NULL);
}

void drishti_gui_text(int32_t x, int32_t y, const uint8_t *s, size_t n, uint32_t rgb, int32_t size, int32_t mono) {
    if (!g_memdc || !s || n == 0) return;
    HFONT font = pick_font(size, mono);
    HGDIOBJ old = SelectObject(g_memdc, font);
    SetBkMode(g_memdc, TRANSPARENT);
    SetTextColor(g_memdc, rgb_ref(rgb));
    int wlen = MultiByteToWideChar(CP_UTF8, 0, (const char *)s, (int)n, NULL, 0);
    if (wlen > 0) {
        wchar_t *wide = (wchar_t *)malloc((size_t)(wlen + 1) * sizeof(wchar_t));
        if (wide) {
            MultiByteToWideChar(CP_UTF8, 0, (const char *)s, (int)n, wide, wlen);
            TextOutW(g_memdc, x, y, wide, wlen);
            free(wide);
        }
    }
    SelectObject(g_memdc, old);
}

int32_t drishti_gui_text_width(const uint8_t *s, size_t n, int32_t size, int32_t mono) {
    if (!g_memdc || !s || n == 0) return 0;
    HFONT font = pick_font(size, mono);
    HGDIOBJ old = SelectObject(g_memdc, font);
    SIZE sz;
    int wlen = MultiByteToWideChar(CP_UTF8, 0, (const char *)s, (int)n, NULL, 0);
    int width = (int)n * 8;
    if (wlen > 0) {
        wchar_t *wide = (wchar_t *)malloc((size_t)(wlen + 1) * sizeof(wchar_t));
        if (wide) {
            MultiByteToWideChar(CP_UTF8, 0, (const char *)s, (int)n, wide, wlen);
            if (GetTextExtentPoint32W(g_memdc, wide, wlen, &sz)) width = sz.cx;
            free(wide);
        }
    }
    SelectObject(g_memdc, old);
    return width;
}

void drishti_gui_image(int32_t x, int32_t y, int32_t dw, int32_t dh, const uint8_t *rgba, size_t nbytes, int32_t sw, int32_t sh) {
    if (!g_memdc || !rgba || dw <= 0 || dh <= 0 || sw <= 0 || sh <= 0) return;
    if (nbytes < (size_t)sw * (size_t)sh * 4) return;
    BITMAPINFO bmi;
    memset(&bmi, 0, sizeof(bmi));
    bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bmi.bmiHeader.biWidth = sw;
    bmi.bmiHeader.biHeight = -sh;
    bmi.bmiHeader.biPlanes = 1;
    bmi.bmiHeader.biBitCount = 32;
    bmi.bmiHeader.biCompression = BI_RGB;
    uint8_t *bgra = (uint8_t *)malloc((size_t)sw * (size_t)sh * 4);
    if (!bgra) return;
    for (int i = 0; i < sw * sh; i++) {
        bgra[i * 4 + 0] = rgba[i * 4 + 2];
        bgra[i * 4 + 1] = rgba[i * 4 + 1];
        bgra[i * 4 + 2] = rgba[i * 4 + 0];
        bgra[i * 4 + 3] = rgba[i * 4 + 3];
    }
    SetStretchBltMode(g_memdc, HALFTONE);
    StretchDIBits(g_memdc, x, y, dw, dh, 0, 0, sw, sh, bgra, &bmi, DIB_RGB_COLORS, SRCCOPY);
    free(bgra);
}

void drishti_gui_present(void) {
    if (!g_hwnd || !g_memdc) return;
    HDC hdc = GetDC(g_hwnd);
    BitBlt(hdc, 0, 0, g_w, g_h, g_memdc, 0, 0, SRCCOPY);
    ReleaseDC(g_hwnd, hdc);
}

uint64_t drishti_gui_rss_bytes(void) {
    PROCESS_MEMORY_COUNTERS pmc;
    memset(&pmc, 0, sizeof(pmc));
    pmc.cb = sizeof(pmc);
    if (!GetProcessMemoryInfo(GetCurrentProcess(), &pmc, sizeof(pmc))) return 0;
    return (uint64_t)pmc.WorkingSetSize;
}

uint32_t drishti_gui_cpu_centi(void) {
    FILETIME create, exit, kernel, user, now;
    if (!GetProcessTimes(GetCurrentProcess(), &create, &exit, &kernel, &user)) return 0;
    GetSystemTimeAsFileTime(&now);
    ULARGE_INTEGER cpu, wall;
    cpu.LowPart = user.dwLowDateTime + kernel.dwLowDateTime;
    cpu.HighPart = user.dwHighDateTime + kernel.dwHighDateTime;
    wall.LowPart = now.dwLowDateTime;
    wall.HighPart = now.dwHighDateTime;
    uint32_t centi = 0;
    if (wall.QuadPart > g_prev_wall.QuadPart && cpu.QuadPart >= g_prev_cpu.QuadPart) {
        ULONGLONG dcpu = cpu.QuadPart - g_prev_cpu.QuadPart;
        ULONGLONG dwall = wall.QuadPart - g_prev_wall.QuadPart;
        centi = (uint32_t)(dcpu * 10000ull / dwall);
    }
    g_prev_cpu = cpu;
    g_prev_wall = wall;
    return centi;
}
