// Copyright 2026 Sefe
// SPDX-License-Identifier: GPL-2.0-or-later

#include QMK_KEYBOARD_H
#include "keymap_spanish.h"
#if __has_include("keymap.h")
#    include "keymap.h"
#endif

enum layer_names {
    _BASE = 0,
    _PAGE = 1,
    _SYMBOL = 2,
    _FUNCTION = 3,
    _NUMBERS = 4,
    _OS = 5
};

#define MO_SYM _SYMBOL
#define MO_FUN _FUNCTION
#define MO_NUM _NUMBERS
#define MO_PAGE _PAGE
#define MO_OS _OS

// clang-format off
const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [_BASE] = LAYOUT_split_3x5_2(
        KC_Q,         KC_W,          KC_E,          KC_R,      KC_T,          KC_Y,         KC_U,             KC_I,          LT(MO_OS, KC_O),          LT(MO_PAGE, KC_P),
        KC_A, LT(MO_SYM, KC_S), KC_D,       LT(MO_FUN, KC_F),        KC_G,          KC_H,         KC_J,             KC_K,          KC_L,          LSFT_T(KC_SCLN),
        KC_Z,         LCTL_T(KC_X),  LALT_T(KC_C),  KC_V,                    KC_B,          LT(MO_NUM, KC_N), KC_M,       LALT_T(KC_COMM), LCTL_T(KC_DOT), ES_MINS,
                                                 KC_ESC, LSFT_T(KC_BSPC),     KC_SPC,        KC_ENT
    ),
    [_PAGE] = LAYOUT_split_3x5_2(
        KC_TRNS,      KC_TRNS,       KC_PGUP,       KC_TRNS,       KC_DEL,       KC_TRNS,      LCA(KC_LSFT),       KC_TRNS,       KC_TRNS,       KC_NO,
        KC_LEFT,      KC_UP,         KC_DOWN,       KC_RGHT,       KC_TRNS,       KC_TRNS,      KC_LGUI,       KC_TRNS,         LCTL(KC_LALT), KC_TRNS,
        KC_TRNS,      KC_HOME,       KC_PGDN,       KC_END,        KC_TRNS,       KC_TRNS,      KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS,
                                                 KC_TRNS,       KC_TRNS,       LALT(KC_TAB), KC_TRNS
    ),
    [_SYMBOL] = LAYOUT_split_3x5_2(
        ES_EXLM,      ES_CIRC,       ES_HASH,       ES_DLR,        ES_PERC,       ES_AT,        ES_AMPR,       ES_ASTR,       ES_LPRN,       ES_RPRN,
        ES_COLN,      KC_NO,         ES_LCBR,       ES_RCBR,       ES_PIPE,       ES_UNDS,      ES_MINS,       ES_EQL,        ES_PLUS,       ES_BSLS,
        ES_LABK,      ES_GRV,        ES_LBRC,       ES_RBRC,       ES_TILD,       ES_RABK,      ES_ACUT,       ES_DQUO,       ES_SLSH,       ES_QUES,
                                                 KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS
    ),
    [_FUNCTION] = LAYOUT_split_3x5_2(
        KC_TRNS,      KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS,      KC_F7,         KC_F8,         KC_F9,         KC_F10,
        KC_TRNS,      KC_TRNS,       KC_TRNS,       KC_NO,         LCTL(KC_LALT), KC_TRNS,      KC_F4,         KC_F5,         KC_F6,         KC_F11,
        KC_TRNS,      KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS,      KC_F1,         KC_F2,         KC_F3,         KC_F12,
                                                 KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS
    ),
    [_NUMBERS] = LAYOUT_split_3x5_2(
        KC_PSLS,      KC_7,          KC_8,          KC_9,          KC_PPLS,       KC_TRNS,      KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS,
        KC_0,         KC_1,          KC_2,          KC_3,          KC_PMNS,       KC_TRNS,      KC_TRNS,       KC_TRNS,       KC_PDOT,         KC_TRNS,
        KC_PAST,      KC_4,          KC_5,          KC_6,          KC_PEQL,       KC_NO,        KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS,
                                                 KC_TRNS,       KC_TRNS,       KC_TRNS,       KC_TRNS
    ),
    [_OS] = LAYOUT_split_3x5_2(
        KC_TRNS,      KC_CAPS,       KC_COLN,       KC_ESC,        ES_IQUE,       KC_TRNS,      ES_QUOT,       ES_DIAE,       KC_TRNS,       KC_DEL,
        KC_TRNS,      KC_PERC,       ES_MINS,       KC_ENT,        KC_TRNS,       KC_TRNS,      KC_LGUI,       KC_TRNS,       KC_TRNS,       KC_TRNS,
        KC_TRNS,      KC_TRNS,       ES_SCLN,       KC_EXLM,       ES_IEXL,       KC_TRNS,      KC_TRNS,       RALT_T(KC_COMM), RCTL_T(KC_DOT), QK_BOOT,
                                                 DF(_BASE),    KC_TAB,        KC_TRNS,         DF(_BASE)
    )
};
// clang-format on

char chordal_hold_handedness(keypos_t key) {
    return key.row < MATRIX_ROWS / 2 ? 'L' : 'R';
}

#ifdef OTHER_KEYMAP_C
#    include OTHER_KEYMAP_C
#endif // OTHER_KEYMAP_C
