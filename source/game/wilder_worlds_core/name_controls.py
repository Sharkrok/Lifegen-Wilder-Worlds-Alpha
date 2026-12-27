from functools import wraps
from . import name_cards as cards, name_mentions as mentions


def restore(widget):
    saved = getattr(widget, "_ww_name_colours", None)
    if saved is None:
        return False
    if isinstance(saved, dict):
        widget.colours.update(saved)
    else:
        widget.text_colour = saved
    widget._ww_name_colours = None
    return True


def accent(widget, colour):

    ids = ["#dark"] if sum((colour.r, colour.g, colour.b)) > 384 else []
    return widget.ui_theme.get_colour("link_text", ids)


def identities(widget, value, cats, game):
    explicit = getattr(widget, "_ww_name_context", None)
    if explicit is False:
        return ()
    if isinstance(explicit, tuple):
        ids = (
            tuple(i for i in explicit if i in cats and mentions.available(cats[i]))
            if getattr(widget, "_ww_name_context_world", None) == id(game.clan)
            else ()
        )
    else:
        identifier = getattr(widget, "cat_id", None)
        cat_object = getattr(widget, "cat_object", None)
        if identifier is None and cat_object is not None:
            identifier = getattr(cat_object, "ID", None)
        if (
            identifier is not None
            and str(identifier) in cats
            and mentions.available(cats[str(identifier)])
            and (cat_object is None or cat_object is cats[str(identifier)])
        ):
            ids = (str(identifier),)
        elif cat_object is not None or identifier is not None:
            ids = ()
        elif value != widget.text and not widget.text_kwargs:
            ids = ()
        else:
            # A plain control has one hit area. A sentence mentioning several cats
            # needs individual text links before it can offer a reliable preview.
            ids = cards.bindings(widget, cats).get(value.strip(), ())
    return ids


def signature(widget):
    game, _ = cards.environment()
    return (
        id(getattr(game, "clan", None)),
        getattr(widget, "text", None),
        dict(getattr(widget, "text_kwargs", {}) or {}),
        getattr(widget, "cat_id", None),
        id(getattr(widget, "cat_object", None)),
    )


def register(widget):
    if not getattr(widget, "_ww_name_control_ready", False):
        return
    widget._ww_name_control_signature = signature(widget)
    changed = restore(widget)
    cards.unregister(widget)
    if cards.BUILDING.get() or getattr(widget, "_ww_name_context", None) is False:
        if changed:
            widget.rebuild()
        return
    game, cats = cards.environment()
    if getattr(getattr(game, "clan", None), "your_cat", None) is None or not cats:
        if changed:
            widget.rebuild()
        return
    from pygame_gui.core.utility import translate

    value = translate(widget.text, **widget.text_kwargs)
    ids = (
        identities(widget, value, cats, game)
        if isinstance(value, str) and value
        else ()
    )
    if not ids:
        if changed:
            widget.rebuild()
        return
    widget._ww_name_plain = True
    widget._ww_name_world = id(game.clan)
    widget._ww_name_links = {mentions.target(ids): ids}
    cards.install(widget.ui_manager).widgets.add(widget)
    if hasattr(widget, "text_colour") and getattr(widget, "_ww_name_whole", False):
        from .clan_colors import accent

        widget._ww_name_colours = widget.text_colour
        widget.text_colour = accent(ids, widget.text_colour, game, cats)
        changed = True
    if changed:
        widget.rebuild()


def install_type(cls):
    if cls.__dict__.get("_ww_name_controls_installed", False):
        return
    native_init, native_text, native_theme = (
        cls.__init__,
        cls.set_text,
        cls.rebuild_from_changed_theme_data,
    )

    @wraps(native_init)
    def init(widget, *args, **kwargs):
        widget._ww_name_control_ready = False
        native_init(widget, *args, **kwargs)
        widget._ww_name_control_ready = True
        register(widget)

    @wraps(native_text)
    def text(widget, *args, **kwargs):
        result = native_text(widget, *args, **kwargs)
        if getattr(widget, "_ww_name_control_signature", None) != signature(widget):
            register(widget)
        return result

    @wraps(native_theme)
    def theme(widget, *args, **kwargs):
        restore(widget)
        result = native_theme(widget, *args, **kwargs)
        register(widget)
        return result

    cls.__init__, cls.set_text, cls.rebuild_from_changed_theme_data = init, text, theme
    cls._ww_name_controls_installed = True


def install_scrollbars(cls):
    """Give short text panels a usable slider when the arrows would fill the track."""
    if cls.__dict__.get("_ww_compact_scrollbars", False):
        return
    rebuild = cls.rebuild

    def fitted(method):
        @wraps(method)
        def fit(bar, *args, **kwargs):
            result = method(bar, *args, **kwargs)
            # Image scrollbars have their own buttons and sizing rules.
            if type(bar) is not cls:
                return result
            if bar.enable_arrow_buttons and bar.scrollable_height <= 5:
                bar._ww_restore_arrows = True
                bar.enable_arrow_buttons = False
                rebuild(bar)
            elif (getattr(bar, "_ww_restore_arrows", False)
                  and bar.background_rect.height > 2 * bar.button_height + 5):
                bar._ww_restore_arrows = False
                bar.enable_arrow_buttons = True
                rebuild(bar)
            return result

        return fit

    cls.rebuild = fitted(rebuild)
    cls.set_dimensions = fitted(cls.set_dimensions)
    cls._ww_compact_scrollbars = True


def install():
    from pygame_gui.elements import UILabel, UIButton, UIVerticalScrollBar

    install_scrollbars(UIVerticalScrollBar)

    install_type(UILabel)
    install_type(UIButton)


def install_roster(cls):
    if getattr(cls, "_ww_name_identity_bound", False):
        return
    native = cls.create_name

    @wraps(native)
    def name(display, index, cat, container):
        result = native(display, index, cat, container)
        cards.set_context(display.cat_names["name" + str(index)], (cat,))
        sprite = display.cat_sprites.get("sprite" + str(index))
        if sprite is not None:
            cards.bind_sprite(sprite.button, cat)
        return result

    cls.create_name = name
    cls._ww_name_identity_bound = True


def install_profile(cls):
    if getattr(cls, "_ww_name_profile_bound", False):
        return
    native = cls.build_profile
    handle = cls.handle_event

    @wraps(handle)
    def event(screen, ev):
        import pygame_gui

        button = screen.profile_elements.get("ww_share")
        if (button is not None and ev.type == pygame_gui.UI_BUTTON_PRESSED
                and ev.ui_element is button):
            from .share_card import save

            save(screen, cards.environment()[0])
            return
        return handle(screen, ev)

    @wraps(native)
    def profile(screen, *args, **kwargs):
        result = native(screen, *args, **kwargs)
        widget = screen.profile_elements.get("cat_name")
        cat = getattr(screen, "the_cat", None)
        if widget is not None and cat is not None:
            cards.set_context(widget, (cat,))
            if cards.profile_known(cat, cards.environment()[0]):
                from .feature_ui import button

                screen.profile_elements["ww_share"] = button(
                    None, (452, 25, 92, 30), "Share", tooltip="Save a PNG of this cat"
                )
        return result

    cls.handle_event = event
    cls.build_profile = profile
    cls._ww_name_profile_bound = True
