#include "gui_host.h"

#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#import <mach/mach.h>
#import <mach/task_info.h>
#include <string.h>
#include <stdlib.h>
#include <sys/time.h>

@interface DrishtiView : NSView
@end

static NSWindow *g_win;
static DrishtiView *g_view;
static NSImage *g_frame;
static int g_w = 1280;
static int g_h = 800;
static int32_t g_ev_a;
static int32_t g_ev_b;
static int32_t g_ev_c;
static int32_t g_pending;
static uint64_t g_prev_cpu_ns;
static uint64_t g_prev_wall_ns;

@implementation DrishtiView
- (BOOL)isFlipped { return YES; }
- (BOOL)acceptsFirstResponder { return YES; }
- (void)drawRect:(NSRect)dirty {
    (void)dirty;
    if (g_frame) {
        [g_frame drawInRect:self.bounds];
    }
}
- (void)keyDown:(NSEvent *)event {
    NSString *chars = event.charactersIgnoringModifiers;
    unsigned short code = event.keyCode;
    int32_t key = 0;
    if (code == 126) key = DRISHTI_KEY_UP;
    else if (code == 125) key = DRISHTI_KEY_DOWN;
    else if (code == 123) key = DRISHTI_KEY_LEFT;
    else if (code == 124) key = DRISHTI_KEY_RIGHT;
    else if (code == 36) key = DRISHTI_KEY_ENTER;
    else if (code == 51) key = DRISHTI_KEY_BACKSPACE;
    else if (code == 48) key = DRISHTI_KEY_TAB;
    else if (code == 53) key = DRISHTI_KEY_ESCAPE;
    else if (code == 116) key = DRISHTI_KEY_PAGE_UP;
    else if (code == 121) key = DRISHTI_KEY_PAGE_DOWN;
    else if (code == 115) key = DRISHTI_KEY_HOME;
    else if (code == 119) key = DRISHTI_KEY_END;
    else if (chars.length == 1) {
        unichar c = [chars characterAtIndex:0];
        if (c >= 32 && c < 127) key = (int32_t)c;
    }
    if (key) {
        g_pending = DRISHTI_EV_KEY;
        g_ev_a = key;
        g_ev_b = (event.modifierFlags & NSEventModifierFlagShift) ? 1 : 0;
        g_ev_c = (event.modifierFlags & NSEventModifierFlagControl) ? 1 : 0;
    }
}
- (void)mouseDown:(NSEvent *)event {
    NSPoint p = [self convertPoint:event.locationInWindow fromView:nil];
    g_pending = DRISHTI_EV_CLICK;
    g_ev_a = (int32_t)p.x;
    g_ev_b = (int32_t)p.y;
    g_ev_c = 1;
}
- (void)mouseMoved:(NSEvent *)event {
    NSPoint p = [self convertPoint:event.locationInWindow fromView:nil];
    g_pending = DRISHTI_EV_MOVE;
    g_ev_a = (int32_t)p.x;
    g_ev_b = (int32_t)p.y;
}
- (void)scrollWheel:(NSEvent *)event {
    g_pending = DRISHTI_EV_SCROLL;
    NSPoint p = [self convertPoint:event.locationInWindow fromView:nil];
    g_ev_a = (int32_t)p.x;
    g_ev_b = (int32_t)p.y;
    CGFloat dy = event.scrollingDeltaY;
    CGFloat dx = event.scrollingDeltaX;
    if ((event.modifierFlags & NSEventModifierFlagShift) || fabs(dx) > fabs(dy)) {
        g_ev_c = dx > 0 ? -30 : 30;
    } else {
        g_ev_c = dy > 0 ? -3 : 3;
    }
}
@end

@interface DrishtiWinDelegate : NSObject <NSWindowDelegate>
@end
@implementation DrishtiWinDelegate
- (BOOL)windowShouldClose:(NSWindow *)sender {
    (void)sender;
    g_pending = DRISHTI_EV_QUIT;
    return NO;
}
- (void)windowDidResize:(NSNotification *)note {
    (void)note;
    NSRect r = [g_view bounds];
    g_w = (int)r.size.width;
    g_h = (int)r.size.height;
    g_pending = DRISHTI_EV_RESIZE;
    g_ev_a = g_w;
    g_ev_b = g_h;
}
@end

static DrishtiWinDelegate *g_delegate;

static uint64_t now_ns(void) {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return (uint64_t)tv.tv_sec * 1000000000ull + (uint64_t)tv.tv_usec * 1000ull;
}

int drishti_gui_open(const uint8_t *title, size_t title_len, int32_t w, int32_t h) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        [NSApp finishLaunching];
        g_w = w > 320 ? w : 1280;
        g_h = h > 240 ? h : 800;
        NSRect rect = NSMakeRect(80, 80, g_w, g_h);
        g_win = [[NSWindow alloc] initWithContentRect:rect
                                            styleMask:(NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable | NSWindowStyleMaskMiniaturizable)
                                              backing:NSBackingStoreBuffered
                                                defer:NO];
        NSString *name = [[NSString alloc] initWithBytes:title length:title_len encoding:NSUTF8StringEncoding];
        [g_win setTitle:name ? name : @"Drishti"];
        [g_win setAcceptsMouseMovedEvents:YES];
        g_view = [[DrishtiView alloc] initWithFrame:rect];
        [g_win setContentView:g_view];
        g_delegate = [DrishtiWinDelegate new];
        [g_win setDelegate:g_delegate];
        [g_win makeKeyAndOrderFront:nil];
        [g_win makeFirstResponder:g_view];
        [NSApp activateIgnoringOtherApps:YES];
        g_pending = 0;
        g_prev_cpu_ns = 0;
        g_prev_wall_ns = now_ns();
        return 1;
    }
}

void drishti_gui_close(void) {
    @autoreleasepool {
        [g_win close];
        g_win = nil;
        g_view = nil;
        g_frame = nil;
    }
}

int32_t drishti_gui_width(void) { return g_w; }
int32_t drishti_gui_height(void) { return g_h; }

int32_t drishti_gui_poll(int32_t timeout_ms) {
    @autoreleasepool {
        if (g_pending) {
            int32_t ev = g_pending;
            g_pending = 0;
            return ev;
        }
        NSDate *until = [NSDate dateWithTimeIntervalSinceNow:(timeout_ms / 1000.0)];
        NSEvent *event = [NSApp nextEventMatchingMask:NSEventMaskAny
                                            untilDate:until
                                               inMode:NSDefaultRunLoopMode
                                              dequeue:YES];
        if (event) {
            [NSApp sendEvent:event];
        }
        if (g_pending) {
            int32_t ev = g_pending;
            g_pending = 0;
            return ev;
        }
        return DRISHTI_EV_NONE;
    }
}

int32_t drishti_gui_event_a(void) { return g_ev_a; }
int32_t drishti_gui_event_b(void) { return g_ev_b; }
int32_t drishti_gui_event_c(void) { return g_ev_c; }

void drishti_gui_begin(void) {
    NSSize size = NSMakeSize(g_w, g_h);
    g_frame = [[NSImage alloc] initWithSize:size];
    [g_frame lockFocusFlipped:YES];
    [[NSColor colorWithCalibratedRed:0.051 green:0.067 blue:0.090 alpha:1] setFill];
    NSRectFill(NSMakeRect(0, 0, g_w, g_h));
}

static NSColor *rgb_color(uint32_t rgb) {
    CGFloat r = ((rgb >> 16) & 0xff) / 255.0;
    CGFloat g = ((rgb >> 8) & 0xff) / 255.0;
    CGFloat b = (rgb & 0xff) / 255.0;
    return [NSColor colorWithCalibratedRed:r green:g blue:b alpha:1];
}

void drishti_gui_fill(int32_t x, int32_t y, int32_t w, int32_t h, uint32_t rgb) {
    [rgb_color(rgb) setFill];
    NSRectFill(NSMakeRect(x, y, w, h));
}

void drishti_gui_round_fill(int32_t x, int32_t y, int32_t w, int32_t h, int32_t r, uint32_t rgb) {
    [rgb_color(rgb) setFill];
    NSBezierPath *path = [NSBezierPath bezierPathWithRoundedRect:NSMakeRect(x, y, w, h) xRadius:r yRadius:r];
    [path fill];
}

void drishti_gui_clip(int32_t x, int32_t y, int32_t w, int32_t h) {
    NSRectClip(NSMakeRect(x, y, w, h));
}

void drishti_gui_unclip(void) {
}

void drishti_gui_text(int32_t x, int32_t y, const uint8_t *s, size_t n, uint32_t rgb, int32_t size, int32_t mono) {
    if (!s || n == 0) return;
    NSString *text = [[NSString alloc] initWithBytes:s length:n encoding:NSUTF8StringEncoding];
    if (!text) return;
    NSFont *font = mono
        ? ([NSFont fontWithName:@"SF Mono" size:size] ?: [NSFont fontWithName:@"Menlo" size:size] ?: [NSFont userFixedPitchFontOfSize:size])
        : [NSFont systemFontOfSize:size];
    NSDictionary *attrs = @{
        NSFontAttributeName: font,
        NSForegroundColorAttributeName: rgb_color(rgb)
    };
    [text drawAtPoint:NSMakePoint(x, y) withAttributes:attrs];
}

int32_t drishti_gui_text_width(const uint8_t *s, size_t n, int32_t size, int32_t mono) {
    if (!s || n == 0) return 0;
    NSString *text = [[NSString alloc] initWithBytes:s length:n encoding:NSUTF8StringEncoding];
    if (!text) return (int32_t)n * 8;
    NSFont *font = mono
        ? ([NSFont fontWithName:@"SF Mono" size:size] ?: [NSFont fontWithName:@"Menlo" size:size] ?: [NSFont userFixedPitchFontOfSize:size])
        : [NSFont systemFontOfSize:size];
    return (int32_t)[text sizeWithAttributes:@{ NSFontAttributeName: font }].width;
}

void drishti_gui_image(int32_t x, int32_t y, int32_t dw, int32_t dh, const uint8_t *rgba, size_t nbytes, int32_t sw, int32_t sh) {
    if (!rgba || dw <= 0 || dh <= 0 || sw <= 0 || sh <= 0) return;
    if (nbytes < (size_t)sw * (size_t)sh * 4) return;
    NSBitmapImageRep *rep = [[NSBitmapImageRep alloc]
        initWithBitmapDataPlanes:NULL
                      pixelsWide:sw
                      pixelsHigh:sh
                   bitsPerSample:8
                 samplesPerPixel:4
                        hasAlpha:YES
                        isPlanar:NO
                  colorSpaceName:NSCalibratedRGBColorSpace
                     bytesPerRow:sw * 4
                    bitsPerPixel:32];
    memcpy([rep bitmapData], rgba, (size_t)sw * (size_t)sh * 4);
    NSImage *img = [[NSImage alloc] initWithSize:NSMakeSize(sw, sh)];
    [img addRepresentation:rep];
    [img drawInRect:NSMakeRect(x, y, dw, dh)
           fromRect:NSZeroRect
          operation:NSCompositingOperationSourceOver
           fraction:1.0];
}

void drishti_gui_present(void) {
    [g_frame unlockFocus];
    [g_view setNeedsDisplay:YES];
    [g_view displayIfNeeded];
}

uint64_t drishti_gui_rss_bytes(void) {
    mach_task_basic_info_data_t info;
    mach_msg_type_number_t count = MACH_TASK_BASIC_INFO_COUNT;
    if (task_info(mach_task_self(), MACH_TASK_BASIC_INFO, (task_info_t)&info, &count) != KERN_SUCCESS) {
        return 0;
    }
    return (uint64_t)info.resident_size;
}

uint32_t drishti_gui_cpu_centi(void) {
    struct task_thread_times_info tinfo;
    mach_msg_type_number_t count = TASK_THREAD_TIMES_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_THREAD_TIMES_INFO, (task_info_t)&tinfo, &count) != KERN_SUCCESS) {
        return 0;
    }
    uint64_t cpu = (uint64_t)tinfo.user_time.seconds * 1000000000ull + (uint64_t)tinfo.user_time.microseconds * 1000ull
        + (uint64_t)tinfo.system_time.seconds * 1000000000ull + (uint64_t)tinfo.system_time.microseconds * 1000ull;
    uint64_t wall = now_ns();
    uint32_t centi = 0;
    if (g_prev_cpu_ns > 0 && wall > g_prev_wall_ns) {
        uint64_t dcpu = cpu - g_prev_cpu_ns;
        uint64_t dwall = wall - g_prev_wall_ns;
        centi = (uint32_t)(dcpu * 10000ull / dwall);
    }
    g_prev_cpu_ns = cpu;
    g_prev_wall_ns = wall;
    return centi;
}
