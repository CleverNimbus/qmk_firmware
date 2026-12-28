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

#define T______ KC_TRNS
#define T_____Q KC_TRNS
#define T_____W KC_TRNS
#define T_____E KC_TRNS
#define T_____R KC_TRNS
#define T_____T KC_TRNS
#define T_____Y KC_TRNS
#define T_____U KC_TRNS
#define T_____I KC_TRNS
#define T_____O KC_TRNS
#define T_____P KC_TRNS

#define T_____A KC_TRNS
#define T_____S KC_TRNS
#define T_____D KC_TRNS
#define T_____G KC_TRNS
#define T_____H KC_TRNS
#define T_____J KC_TRNS
#define T_____K KC_TRNS
#define T_____L KC_TRNS
#define T_____Ñ KC_TRNS

#define T_____Z KC_TRNS

// clang-format off
const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [_BASE] = LAYOUT_split_3x5_2(
        KC_Q,   KC_W,              KC_E,          KC_R,                 KC_T,               KC_Y,             KC_U,    KC_I,               LT(MO_OS, KC_O),    LT(MO_PAGE, KC_P),
        KC_A,   LT(MO_SYM, KC_S),  KC_D,          LT(MO_FUN, KC_F),     KC_G,               KC_H,             KC_J,    KC_K,               KC_L,               LSFT_T(KC_SCLN),
        KC_Z,   LCTL_T(KC_X),      LALT_T(KC_C),  KC_V,                 KC_B,               LT(MO_NUM, KC_N), KC_M,    LALT_T(KC_COMM),    LCTL_T(KC_DOT),     ES_MINS,
                                                  KC_ESC,               LSFT_T(KC_BSPC),    KC_SPC,           KC_ENT
    ),
    [_PAGE] = LAYOUT_split_3x5_2(
        T_____Q,      T_____W,       KC_PGUP,       T_____R,       KC_DEL,        T_____Y,      LCA(KC_LSFT),       T_____I,       T_____O,       KC_NO,
        KC_LEFT,      KC_UP,         KC_DOWN,       KC_RGHT,       T_____G,       T_____H,      KC_LGUI,            T_____K,       LCTL(KC_LALT), T_____Ñ,
        T_____Z,      KC_HOME,       KC_PGDN,       KC_END,        T______,       T______,      T______,            T______,       T______,       T______,
                                                    T______,       T______,       LALT(KC_TAB), T______
    ),
    [_SYMBOL] = LAYOUT_split_3x5_2(
        ES_EXLM,      ES_CIRC,       ES_HASH,       ES_DLR,        ES_PERC,       ES_AT,        ES_AMPR,            ES_ASTR,            ES_LPRN,        ES_RPRN,
        ES_COLN,      KC_NO,         ES_LCBR,       ES_RCBR,       ES_PIPE,       ES_UNDS,      ES_MINS,            ES_EQL,             ES_PLUS,        ES_BSLS,
        ES_LABK,      ES_GRV,        ES_LBRC,       ES_RBRC,       ES_TILD,       ES_RABK,      ES_ACUT,            ES_DQUO,            ES_SLSH,        ES_QUES,
                                                    T______,       T______,       T______,      T______
    ),
    [_FUNCTION] = LAYOUT_split_3x5_2(
        T_____Q,      T_____W,       T_____E,       T_____R,       T_____T,       T_____Y,      KC_F7,              KC_F8,              KC_F9,          KC_F10,
        T_____A,      T_____S,       T_____D,       KC_NO,         LCTL(KC_LALT), T_____H,      KC_F4,              KC_F5,              KC_F6,          KC_F11,
        T_____Z,      T______,       T______,       T______,       T______,       T______,      KC_F1,              KC_F2,              KC_F3,          KC_F12,
                                                    T______,       T______,       T______,      T______
    ),
    [_NUMBERS] = LAYOUT_split_3x5_2(
        KC_PSLS,      KC_7,          KC_8,          KC_9,          KC_PPLS,       T_____Y,      T_____U,            T_____I,            T_____O,        T_____P,
        KC_0,         KC_1,          KC_2,          KC_3,          KC_PMNS,       T_____H,      T_____J,            T_____K,            KC_PDOT,        T_____Ñ,
        KC_PAST,      KC_4,          KC_5,          KC_6,          KC_PEQL,       KC_NO,        T______,            T______,            T______,        T______,
                                                    T______,       T______,       T______,      T______
    ),
    [_OS] = LAYOUT_split_3x5_2(
        T_____Q,      KC_CAPS,       KC_COLN,       KC_ESC,        ES_IQUE,       T_____Y,      ES_QUOT,            ES_DIAE,            T_____O,        KC_DEL,
        T_____A,      KC_PERC,       ES_MINS,       KC_ENT,        T_____G,       T_____H,      KC_LGUI,            T_____K,            T_____L,        T_____Ñ,
        T_____Z,      T______,       ES_SCLN,       KC_EXLM,       ES_IEXL,       T______,      T______,            RALT_T(KC_COMM),    RCTL_T(KC_DOT), QK_BOOT,
                                                    DF(_BASE),     KC_TAB,        T______,      DF(_BASE)
    )
};


#ifdef COMBO_ENABLE
    enum combo_events {
        // Left Hand
        COMBO_ESC,
        COMBO_TAB,
        COMBO_LEFT,
        COMBO_RIGHT,
        COMBO_UP,
        COMBO_DOWN,
        COMBO_CAPSLOCK,
        COMBO_CAPSWORD,

        // Right Hand
        COMBO_BSPC,
        COMBO_DELETE,
    };

    // Left Hand
    const uint16_t PROGMEM combo_esc[] =            {KC_Q,      KC_W,               COMBO_END};
    const uint16_t PROGMEM combo_tab[] =            {KC_R,      KC_T,               COMBO_END};
    const uint16_t PROGMEM combo_left[] =           {KC_A,      KC_S,               COMBO_END};
    const uint16_t PROGMEM combo_right[] =          {KC_D,      KC_F,               COMBO_END};
    const uint16_t PROGMEM combo_up[] =             {KC_W,      KC_E,               COMBO_END};
    const uint16_t PROGMEM combo_down[] =           {KC_S,      KC_D,               COMBO_END};
    const uint16_t PROGMEM combo_capslock[] =       {KC_Z,      KC_X,               COMBO_END};
    const uint16_t PROGMEM combo_capsword[] =       {KC_X,      KC_C,               COMBO_END};

    // Right Hand
    const uint16_t PROGMEM combo_bspc[] =           {KC_O,      KC_P,               COMBO_END};
    const uint16_t PROGMEM combo_delete[] =         {KC_L,      LSFT_T(KC_SCLN),    COMBO_END};

    combo_t key_combos[] = {
        // Left Hand
        [COMBO_ESC] =       COMBO(      combo_esc,           KC_ESC),
        [COMBO_TAB] =       COMBO(      combo_tab,           KC_TAB),
        [COMBO_LEFT] =      COMBO(      combo_left,          KC_LEFT),
        [COMBO_RIGHT] =     COMBO(      combo_right,         KC_RIGHT),
        [COMBO_UP] =        COMBO(      combo_up,            KC_UP),
        [COMBO_DOWN] =      COMBO(      combo_down,          KC_DOWN),
        [COMBO_CAPSLOCK] =  COMBO(      combo_capslock,      KC_CAPS),
        [COMBO_CAPSWORD] =  COMBO(      combo_capsword,      CW_TOGG),

        // Right Hand
        [COMBO_BSPC] =      COMBO(      combo_bspc,          KC_BSPC),
        [COMBO_DELETE] =    COMBO(      combo_delete,        KC_DEL),
    };
#endif

// clang-format on

char chordal_hold_handedness(keypos_t key) {
    return key.row < MATRIX_ROWS / 2 ? 'L' : 'R';
}

#ifdef OTHER_KEYMAP_C
#    include OTHER_KEYMAP_C
#endif // OTHER_KEYMAP_C
