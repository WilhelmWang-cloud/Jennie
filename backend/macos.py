"""AppKit integration. macOS 26+ can host an actual NSGlassEffectView toolbar."""

from __future__ import annotations

import AppKit as NS

LOCALIZATION = {
    "global.ok": "确定", "global.cancel": "取消", "global.saveFile": "导出提示词",
    "cocoa.menu.about": "关于", "cocoa.menu.services": "服务", "cocoa.menu.view": "显示",
    "cocoa.menu.edit": "编辑", "cocoa.menu.hide": "隐藏", "cocoa.menu.hideOthers": "隐藏其他",
    "cocoa.menu.showAll": "全部显示", "cocoa.menu.quit": "退出", "cocoa.menu.fullscreen": "进入全屏幕",
    "cocoa.menu.cut": "剪切", "cocoa.menu.copy": "拷贝", "cocoa.menu.paste": "粘贴",
    "cocoa.menu.selectAll": "全选",
}

_ACTIONS = (
    ("square.and.pencil", "新建任务  ⌘N", "btn-new-task"),
    ("clock.arrow.circlepath", "历史记录  ⇧⌘H", "btn-history"),
    ("gearshape", "设置  ⌘,", "btn-settings"),
)


class ToolbarTarget(NS.NSObject):
    def press_(self, sender):
        target = _ACTIONS[sender.tag()][2]
        js = f"if (!document.querySelector('dialog[open]')) document.getElementById('{target}').click()"
        self.web.evaluateJavaScript_completionHandler_(js, None)


def prepare_window(window):
    native = window.native
    native.setStyleMask_(native.styleMask() | NS.NSWindowStyleMaskFullSizeContentView)
    native.setTitleVisibility_(NS.NSWindowTitleHidden)
    native.setTitlebarAppearsTransparent_(True)
    native.setFrameAutosaveName_("Jennie.Main")


def install_toolbar(bridge):
    """Runs on the AppKit thread once WKWebView has been placed in the NSWindow."""
    if not hasattr(NS, "NSGlassEffectView") or bridge._glass is not None:
        return
    view = bridge._window.native.contentView()
    target = ToolbarTarget.new()
    target.web = view
    glass = NS.NSGlassEffectView.alloc().initWithFrame_(NS.NSMakeRect(0, 0, 136, 44))
    glass.setCornerRadius_(22)
    glass.setTranslatesAutoresizingMaskIntoConstraints_(False)
    if hasattr(glass, "setEffectIsInteractive_"):
        glass.setEffectIsInteractive_(True)
    group = NS.NSView.alloc().initWithFrame_(NS.NSMakeRect(0, 0, 136, 44))
    for index, (symbol, title, _) in enumerate(_ACTIONS):
        image = NS.NSImage.imageWithSystemSymbolName_accessibilityDescription_(symbol, title)
        button = NS.NSButton.buttonWithImage_target_action_(image, target, "press:")
        button.setBordered_(False)
        button.setBezelStyle_(NS.NSBezelStyleRegularSquare)
        button.setToolTip_(title)
        button.setAccessibilityLabel_(title)
        button.setTag_(index)
        button.setFrame_(NS.NSMakeRect(5 + index * 42, 2, 42, 40))
        group.addSubview_(button)
    glass.setContentView_(group)
    glass.setHidden_(True)
    view.addSubview_(glass)
    NS.NSLayoutConstraint.activateConstraints_([
        glass.widthAnchor().constraintEqualToConstant_(136),
        glass.heightAnchor().constraintEqualToConstant_(44),
        glass.topAnchor().constraintEqualToAnchor_constant_(view.topAnchor(), 28),
        glass.trailingAnchor().constraintEqualToAnchor_constant_(view.trailingAnchor(), -28),
    ])
    bridge._target = target  # AppKit's target reference is weak.
    bridge._glass = glass
