class_name GothicStyle
extends RefCounted

const OBSIDIAN: Color = Color(0.05, 0.06, 0.07, 1.0)
const EMERALD: Color = Color(0.09, 0.25, 0.16, 1.0)
const EMERALD_BRIGHT: Color = Color(0.18, 0.56, 0.34, 1.0)
const GOLD: Color = Color(0.83, 0.67, 0.28, 1.0)
const GOLD_BRIGHT: Color = Color(0.98, 0.84, 0.44, 1.0)
const GOLD_DARK: Color = Color(0.46, 0.37, 0.16, 1.0)
const IVORY: Color = Color(0.92, 0.89, 0.80, 1.0)
const MUTED: Color = Color(0.60, 0.59, 0.55, 1.0)
const CRIMSON: Color = Color(0.82, 0.22, 0.20, 1.0)
const CYAN: Color = Color(0.28, 0.86, 0.96, 1.0)
const AMBER: Color = Color(0.95, 0.62, 0.18, 1.0)
const VIOLET: Color = Color(0.72, 0.36, 0.96, 1.0)

# Chaos Gate x Dark Angels Tactical Hybrid Tokens
const SLATE_DARK: Color = Color(0.035, 0.070, 0.092, 1.0)
const ICE_CYAN: Color = Color(0.16, 0.78, 0.94, 1.0)
const ICE_CYAN_BRIGHT: Color = Color(0.46, 0.94, 1.0, 1.0)
const TOXIC_GREEN: Color = Color(0.55, 0.88, 0.16, 1.0)
const WARP_VIOLET: Color = Color(0.66, 0.30, 1.0, 1.0)

static var _header_font: Font = null
static var _ui_font: Font = null
static var _chamfer_cache: Dictionary = {}
static var _tex_cache: Dictionary = {}


static func get_header_font() -> Font:
	if _header_font == null:
		var sf: SystemFont = SystemFont.new()
		sf.font_names = PackedStringArray(["Cinzel", "Georgia", "Palatino Linotype", "Times New Roman"])
		sf.font_weight = 700
		_header_font = sf
	return _header_font


static func get_ui_font() -> Font:
	if _ui_font == null:
		var sf: SystemFont = SystemFont.new()
		sf.font_names = PackedStringArray(["Segoe UI", "Trebuchet MS", "Arial"])
		sf.font_weight = 600
		_ui_font = sf
	return _ui_font


static func make_panel_style(
	bg_alpha: float = 0.84,
	border_color: Color = GOLD_DARK,
	border_width: int = 1,
	corner_radius: int = 4,
	bg_color: Color = OBSIDIAN
) -> StyleBoxFlat:
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = Color(bg_color.r, bg_color.g, bg_color.b, bg_alpha)
	sb.border_color = border_color
	sb.set_border_width_all(border_width)
	sb.set_corner_radius_all(corner_radius)
	sb.shadow_color = Color(0.0, 0.0, 0.0, 0.45)
	sb.shadow_size = 6
	sb.shadow_offset = Vector2(0, 2)
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb


static func make_button_style(
	state: String = "normal",
	primary: bool = false,
	danger: bool = false,
	corner_radius: int = 3
) -> StyleBoxFlat:
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.set_corner_radius_all(corner_radius)
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6

	if danger:
		match state:
			"hover":
				sb.bg_color = Color(0.42, 0.10, 0.10, 0.94)
				sb.border_color = Color(1.0, 0.42, 0.36, 0.95)
				sb.set_border_width_all(2)
			"pressed":
				sb.bg_color = Color(0.28, 0.06, 0.06, 0.98)
				sb.border_color = CRIMSON
				sb.set_border_width_all(2)
			"disabled":
				sb.bg_color = Color(0.14, 0.08, 0.08, 0.55)
				sb.border_color = Color(0.35, 0.18, 0.18, 0.5)
				sb.set_border_width_all(1)
			_:
				sb.bg_color = Color(0.26, 0.08, 0.08, 0.88)
				sb.border_color = Color(0.66, 0.22, 0.20, 0.9)
				sb.set_border_width_all(1)
		return sb

	if primary:
		match state:
			"hover":
				sb.bg_color = Color(0.16, 0.44, 0.26, 0.96)
				sb.border_color = GOLD_BRIGHT
				sb.set_border_width_all(2)
			"pressed":
				sb.bg_color = Color(0.08, 0.24, 0.14, 0.98)
				sb.border_color = GOLD
				sb.set_border_width_all(2)
			"disabled":
				sb.bg_color = Color(0.09, 0.13, 0.10, 0.55)
				sb.border_color = Color(0.35, 0.32, 0.22, 0.45)
				sb.set_border_width_all(1)
			_:
				sb.bg_color = Color(0.11, 0.31, 0.19, 0.92)
				sb.border_color = GOLD
				sb.set_border_width_all(1)
		return sb

	match state:
		"hover":
			sb.bg_color = Color(0.11, 0.22, 0.16, 0.92)
			sb.border_color = GOLD_BRIGHT
			sb.set_border_width_all(1)
		"pressed":
			sb.bg_color = Color(0.07, 0.15, 0.11, 0.98)
			sb.border_color = GOLD
			sb.set_border_width_all(2)
		"disabled":
			sb.bg_color = Color(0.06, 0.07, 0.08, 0.48)
			sb.border_color = Color(0.28, 0.24, 0.15, 0.40)
			sb.set_border_width_all(1)
		_:
			sb.bg_color = Color(0.07, 0.09, 0.10, 0.84)
			sb.border_color = GOLD_DARK
			sb.set_border_width_all(1)
	return sb


static func apply_button_theme(btn: Button, primary: bool = false, danger: bool = false, font_size: int = 13) -> void:
	btn.add_theme_stylebox_override("normal", make_button_style("normal", primary, danger))
	btn.add_theme_stylebox_override("hover", make_button_style("hover", primary, danger))
	btn.add_theme_stylebox_override("pressed", make_button_style("pressed", primary, danger))
	btn.add_theme_stylebox_override("focus", make_button_style("hover", primary, danger))
	btn.add_theme_stylebox_override("disabled", make_button_style("disabled", primary, danger))
	btn.add_theme_font_override("font", get_ui_font())
	btn.add_theme_font_size_override("font_size", font_size)
	if primary:
		btn.add_theme_color_override("font_color", GOLD_BRIGHT)
		btn.add_theme_color_override("font_hover_color", Color(1.0, 0.96, 0.80))
		btn.add_theme_color_override("font_pressed_color", GOLD)
	elif danger:
		btn.add_theme_color_override("font_color", Color(1.0, 0.80, 0.78))
		btn.add_theme_color_override("font_hover_color", Color(1.0, 0.94, 0.92))
	else:
		btn.add_theme_color_override("font_color", IVORY)
		btn.add_theme_color_override("font_hover_color", GOLD_BRIGHT)
		btn.add_theme_color_override("font_pressed_color", GOLD)
	btn.add_theme_color_override("font_disabled_color", Color(0.45, 0.44, 0.40, 0.65))
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND


static func make_badge_label(text: String, color: Color = GOLD, font_size: int = 11) -> PanelContainer:
	var panel: PanelContainer = PanelContainer.new()
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = Color(color.r * 0.22, color.g * 0.22, color.b * 0.22, 0.88)
	sb.border_color = Color(color.r, color.g, color.b, 0.85)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(3)
	sb.content_margin_left = 7
	sb.content_margin_right = 7
	sb.content_margin_top = 2
	sb.content_margin_bottom = 2
	panel.add_theme_stylebox_override("panel", sb)

	var lbl: Label = Label.new()
	lbl.text = text
	lbl.add_theme_font_override("font", get_ui_font())
	lbl.add_theme_font_size_override("font_size", font_size)
	lbl.add_theme_color_override("font_color", color.lightened(0.25))
	panel.add_child(lbl)
	return panel


static func make_section_title(text: String, font_size: int = 13, color: Color = GOLD) -> Label:
	var lbl: Label = Label.new()
	lbl.text = text
	lbl.add_theme_font_override("font", get_header_font())
	lbl.add_theme_font_size_override("font_size", font_size)
	lbl.add_theme_color_override("font_color", color)
	lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	lbl.add_theme_constant_override("shadow_offset_y", 1)
	return lbl


static func make_divider(color: Color = GOLD_DARK, thickness: int = 1) -> ColorRect:
	var div: ColorRect = ColorRect.new()
	div.color = Color(color.r, color.g, color.b, 0.65)
	div.custom_minimum_size = Vector2(0, thickness)
	div.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return div


static func get_wing_color(wing: String) -> Color:
	match wing.to_lower():
		"deathwing":
			return Color(0.88, 0.84, 0.68)
		"ravenwing":
			return Color(0.76, 0.28, 0.28)
		"inner_circle":
			return Color(0.46, 0.78, 1.0)
		_:
			return Color(0.28, 0.78, 0.44)


static func get_wing_label(wing: String) -> String:
	match wing.to_lower():
		"deathwing":
			return "DEATHWING"
		"ravenwing":
			return "RAVENWING"
		"inner_circle":
			return "INNER CIRCLE"
		_:
			return "GREENWING"


static func load_texture_safe(path: String) -> Texture2D:
	if path.is_empty():
		return null
	if _tex_cache.has(path):
		return _tex_cache[path] as Texture2D
	if ResourceLoader.exists(path):
		var tex: Texture2D = load(path) as Texture2D
		if tex != null:
			_tex_cache[path] = tex
		return tex
	return null


static func make_chamfer_panel_style(
	bg_col: Color = SLATE_DARK,
	border_col: Color = ICE_CYAN,
	bg_alpha: float = 0.86,
	chamfer_px: int = 10,
	border_px: int = 2
) -> StyleBoxTexture:
	var key: String = "%s_%s_%.2f_%d_%d" % [bg_col.to_html(false), border_col.to_html(false), bg_alpha, chamfer_px, border_px]
	var tex: ImageTexture = _chamfer_cache.get(key) as ImageTexture
	if tex == null:
		var sz: int = 64
		var img: Image = Image.create(sz, sz, false, Image.FORMAT_RGBA8)
		var glow_pad: int = 2
		var ch: float = float(chamfer_px)
		var bw: float = float(border_px)
		var half: float = float(sz) * 0.5
		var inner_half: float = half - float(glow_pad)
		var bright_b: Color = border_col.lightened(0.32)

		for y: int in range(sz):
			for x: int in range(sz):
				var px: float = absf((float(x) + 0.5) - half)
				var py: float = absf((float(y) + 0.5) - half)
				# Chamfered octagonal signed distance (negative = inside)
				var d_box: float = maxf(px - inner_half, py - inner_half)
				var d_diag: float = (px + py - (inner_half * 2.0 - ch)) * 0.70710678
				var sd: float = maxf(d_box, d_diag)
				var col: Color = Color(0, 0, 0, 0)
				if sd > 0.0:
					if sd < float(glow_pad) + 0.4:
						var ga: float = pow(1.0 - clampf(sd / (float(glow_pad) + 0.4), 0.0, 1.0), 1.8) * 0.34
						col = Color(border_col.r, border_col.g, border_col.b, ga)
				elif sd >= -bw:
					# Outer beveled border with subtle top specular sheen
					var top_boost: float = clampf(1.0 - (float(y) / float(sz)) * 1.4, 0.0, 1.0)
					var bc: Color = border_col.lerp(bright_b, top_boost * 0.65)
					col = Color(bc.r, bc.g, bc.b, 0.96)
				elif sd >= -(bw + 1.0):
					# Crisp hairline inner highlight
					var hi_w: float = clampf(1.0 - (float(y) / float(sz)) * 1.5, 0.15, 0.55)
					col = Color(
						lerpf(bg_col.r, bright_b.r, hi_w),
						lerpf(bg_col.g, bright_b.g, hi_w),
						lerpf(bg_col.b, bright_b.b, hi_w),
						clampf(bg_alpha + 0.06, 0.0, 1.0)
					)
				else:
					# Subtle top-to-bottom slate gradient inside panel
					var gy: float = float(y) / float(sz)
					var lift: float = (1.0 - gy) * 0.045
					col = Color(bg_col.r + lift, bg_col.g + lift * 1.3, bg_col.b + lift * 1.5, bg_alpha)
				img.set_pixel(x, y, col)
		tex = ImageTexture.create_from_image(img)
		_chamfer_cache[key] = tex

	var st: StyleBoxTexture = StyleBoxTexture.new()
	st.texture = tex
	var margin: float = float(maxi(14, chamfer_px + 5))
	st.texture_margin_left = margin
	st.texture_margin_right = margin
	st.texture_margin_top = margin
	st.texture_margin_bottom = margin
	st.content_margin_left = 10
	st.content_margin_right = 10
	st.content_margin_top = 6
	st.content_margin_bottom = 6
	return st


static func make_circle_badge_style(bg_col: Color, border_col: Color, border_w: int = 2) -> StyleBoxFlat:
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = bg_col
	sb.border_color = border_col
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(999)
	sb.shadow_color = Color(border_col.r, border_col.g, border_col.b, 0.28)
	sb.shadow_size = 4
	return sb


static func apply_chamfer_button_theme(btn: Button, primary: bool = false, danger: bool = false, font_size: int = 13) -> void:
	var bg_n: Color = Color(0.06, 0.24, 0.34) if primary else (Color(0.24, 0.06, 0.07) if danger else SLATE_DARK)
	var bg_h: Color = Color(0.11, 0.38, 0.50) if primary else (Color(0.38, 0.09, 0.10) if danger else Color(0.08, 0.20, 0.28))
	var bg_p: Color = Color(0.04, 0.16, 0.24) if primary else (Color(0.18, 0.04, 0.05) if danger else Color(0.04, 0.12, 0.18))
	var br_n: Color = ICE_CYAN_BRIGHT if primary else (CRIMSON if danger else ICE_CYAN)
	var br_h: Color = GOLD_BRIGHT if primary else (Color(1.0, 0.48, 0.40) if danger else ICE_CYAN_BRIGHT)
	var sn: StyleBoxTexture = make_chamfer_panel_style(bg_n, br_n, 0.92 if primary else 0.86, 8, 2 if primary else 1)
	var sh: StyleBoxTexture = make_chamfer_panel_style(bg_h, br_h, 0.98, 8, 2)
	var sp: StyleBoxTexture = make_chamfer_panel_style(bg_p, br_n, 0.98, 8, 2)
	var sd: StyleBoxTexture = make_chamfer_panel_style(Color(0.05, 0.07, 0.08), Color(0.22, 0.28, 0.32), 0.52, 8, 1)
	for st: StyleBoxTexture in [sn, sh, sp, sd]:
		st.content_margin_left = 14
		st.content_margin_right = 14
		st.content_margin_top = 6
		st.content_margin_bottom = 6
	btn.add_theme_stylebox_override("normal", sn)
	btn.add_theme_stylebox_override("hover", sh)
	btn.add_theme_stylebox_override("pressed", sp)
	btn.add_theme_stylebox_override("focus", sh)
	btn.add_theme_stylebox_override("disabled", sd)
	btn.add_theme_font_override("font", get_header_font())
	btn.add_theme_font_size_override("font_size", font_size)
	btn.add_theme_color_override("font_color", Color(0.95, 0.99, 1.0) if primary else (Color(1.0, 0.84, 0.80) if danger else Color(0.88, 0.96, 1.0)))
	btn.add_theme_color_override("font_hover_color", GOLD_BRIGHT if primary else Color(1.0, 1.0, 1.0))
	btn.add_theme_color_override("font_pressed_color", br_n)
	btn.add_theme_color_override("font_disabled_color", Color(0.45, 0.50, 0.54, 0.65))
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND


static func apply_sleek_rail_button(btn: Button, font_size: int = 15, accent: Color = ICE_CYAN_BRIGHT) -> void:
	var sn: StyleBoxFlat = StyleBoxFlat.new()
	sn.bg_color = Color(0.02, 0.05, 0.07, 0.14)
	sn.border_color = Color(accent.r, accent.g, accent.b, 0.34)
	sn.border_width_left = 2
	sn.border_width_top = 0
	sn.border_width_right = 0
	sn.border_width_bottom = 0
	sn.content_margin_left = 14
	sn.content_margin_right = 14
	sn.content_margin_top = 6
	sn.content_margin_bottom = 6

	var sh: StyleBoxFlat = StyleBoxFlat.new()
	sh.bg_color = Color(0.04, 0.18, 0.26, 0.52)
	sh.border_color = accent
	sh.border_width_left = 4
	sh.border_width_top = 0
	sh.border_width_right = 0
	sh.border_width_bottom = 1
	sh.content_margin_left = 22
	sh.content_margin_right = 14
	sh.content_margin_top = 6
	sh.content_margin_bottom = 6

	var sp: StyleBoxFlat = sh.duplicate() as StyleBoxFlat
	sp.bg_color = Color(0.06, 0.26, 0.36, 0.72)

	btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	btn.add_theme_stylebox_override("normal", sn)
	btn.add_theme_stylebox_override("hover", sh)
	btn.add_theme_stylebox_override("pressed", sp)
	btn.add_theme_stylebox_override("focus", sh)
	btn.add_theme_font_override("font", get_header_font())
	btn.add_theme_font_size_override("font_size", font_size)
	btn.add_theme_color_override("font_color", Color(0.88, 0.94, 0.96, 0.92))
	btn.add_theme_color_override("font_hover_color", Color(1.0, 0.96, 0.80))
	btn.add_theme_color_override("font_pressed_color", accent)
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND


static func play_click_safe(node: Node) -> void:
	if node != null and node.is_inside_tree() and node.has_node("/root/AudioManager"):
		var am: Node = node.get_node("/root/AudioManager")
		if am.has_method("play_click"):
			am.call("play_click")
