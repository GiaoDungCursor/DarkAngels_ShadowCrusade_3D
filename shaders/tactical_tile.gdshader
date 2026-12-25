shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded;

uniform vec4 tint_color : source_color = vec4(0.18, 0.85, 0.45, 0.36);
uniform float border_width = 0.065;
uniform float pulse_speed = 2.8;
uniform float scan_density = 10.0;

void fragment() {
	vec2 uv = UV;
	float edge_x = min(uv.x, 1.0 - uv.x);
	float edge_y = min(uv.y, 1.0 - uv.y);
	float edge_dist = min(edge_x, edge_y);

	float bw = clamp(border_width, 0.01, 0.42);
	float border_core = 1.0 - smoothstep(bw * 0.42, bw * 0.68, edge_dist);
	float border_glow = 1.0 - smoothstep(bw * 0.38, bw * 1.9, edge_dist);

	// Crisp tactical corner L-brackets
	float corner_x = step(0.73, max(uv.x, 1.0 - uv.x));
	float corner_y = step(0.73, max(uv.y, 1.0 - uv.y));
	float corner_mask = max(corner_x, corner_y) * step(edge_dist, bw * 1.25);

	// Subtle animated diagonal shimmer
	float diag = (uv.x + uv.y) * scan_density - TIME * pulse_speed * 0.7;
	float scan = 0.5 + 0.5 * sin(diag * 6.2831853);
	float scan_band = smoothstep(0.70, 1.0, scan) * 0.14;

	float pulse = 0.84 + 0.16 * sin(TIME * pulse_speed);
	float inner_fill = 0.16 + scan_band + 0.06 * border_glow;

	float lum_boost = 1.0 + border_core * 1.05 + corner_mask * 0.75;
	float alpha_mask = clamp(max(inner_fill, border_core * 1.55 + corner_mask * 0.85 + border_glow * 0.40), 0.0, 1.0);

	ALBEDO = tint_color.rgb * lum_boost * pulse;
	ALPHA = clamp(tint_color.a * alpha_mask * pulse, 0.0, 0.94);
}
