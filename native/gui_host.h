#ifndef DRISHTI_GUI_HOST_H
#define DRISHTI_GUI_HOST_H

#include <stddef.h>
#include <stdint.h>

enum {
    DRISHTI_EV_NONE = 0,
    DRISHTI_EV_QUIT = 1,
    DRISHTI_EV_KEY = 2,
    DRISHTI_EV_CLICK = 3,
    DRISHTI_EV_SCROLL = 4,
    DRISHTI_EV_RESIZE = 5,
    DRISHTI_EV_MOVE = 6
};

enum {
    DRISHTI_KEY_UP = 0x101,
    DRISHTI_KEY_DOWN = 0x102,
    DRISHTI_KEY_LEFT = 0x103,
    DRISHTI_KEY_RIGHT = 0x104,
    DRISHTI_KEY_ENTER = 0x105,
    DRISHTI_KEY_BACKSPACE = 0x106,
    DRISHTI_KEY_TAB = 0x107,
    DRISHTI_KEY_ESCAPE = 0x108,
    DRISHTI_KEY_PAGE_UP = 0x109,
    DRISHTI_KEY_PAGE_DOWN = 0x10a,
    DRISHTI_KEY_HOME = 0x10b,
    DRISHTI_KEY_END = 0x10c
};

int drishti_gui_open(const uint8_t *title, size_t title_len, int32_t w, int32_t h);
void drishti_gui_close(void);
int32_t drishti_gui_width(void);
int32_t drishti_gui_height(void);
int32_t drishti_gui_poll(int32_t timeout_ms);
int32_t drishti_gui_event_a(void);
int32_t drishti_gui_event_b(void);
int32_t drishti_gui_event_c(void);
void drishti_gui_begin(void);
void drishti_gui_fill(int32_t x, int32_t y, int32_t w, int32_t h, uint32_t rgb);
void drishti_gui_round_fill(int32_t x, int32_t y, int32_t w, int32_t h, int32_t r, uint32_t rgb);
void drishti_gui_clip(int32_t x, int32_t y, int32_t w, int32_t h);
void drishti_gui_unclip(void);
void drishti_gui_text(int32_t x, int32_t y, const uint8_t *s, size_t n, uint32_t rgb, int32_t size, int32_t mono);
int32_t drishti_gui_text_width(const uint8_t *s, size_t n, int32_t size, int32_t mono);
void drishti_gui_image(int32_t x, int32_t y, int32_t dw, int32_t dh, const uint8_t *rgba, size_t nbytes, int32_t sw, int32_t sh);
void drishti_gui_present(void);
uint64_t drishti_gui_rss_bytes(void);
uint32_t drishti_gui_cpu_centi(void);

#endif
