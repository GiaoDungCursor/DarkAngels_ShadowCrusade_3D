shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded;

uniform vec4 beam_color : source_color = vec4(1.0, 0.85, 0.35, 1.0);
uniform float intensity = 4.0;
uniform float scroll_speed = 6.0;
uniform float fade_alpha = 1.0;

float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float value_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	float a = hash12(i);
	float b = hash12(i + vec2(1.0, 0.0));
	float c = hash12(i + vec2(0.0, 1.0));
	float d = hash12(i + vec2(1.0, 1.0));
	return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

void fragment() {
	vec2 uv = UV;
	float t = TIME * scroll_speed;

	// Electric sinusoidal ripple distorting the beam center axis
	float ripple_a = sin(uv.y * 22.0 - t * 2.1) * 0.045;
	float ripple_b = sin(uv.y * 47.0 - t * 3.4) * 0.022;
	float radial = abs((uv.x - 0.5) * 2.0 + ripple_a + ripple_b);

	// Soft radial halo + searing tight plasma core (clamped > 0 for Vulkan pow safety)
	float halo = pow(max(1.0 - radial, 0.0001), 1.8);
	float core = pow(max(1.0 - radial * 1.45, 0.0001), 3.6);

	// Scrolling high-energy plasma streaks & micro-flicker along beam axis
	float streak_1 = value_noise(vec2(uv.x * 7.0, uv.y * 12.0 - t * 1.35));
	float streak_2 = value_noise(vec2(uv.x * 13.0 + 2.3, uv.y * 24.0 - t * 2.2));
	float energy = mix(0.68, 1.32, streak_1 * 0.65 + streak_2 * 0.35);

	// Thin crackling outer arc filament
	float arc_dist = abs(radial - (0.36 + 0.16 * sin(uv.y * 31.0 - t * 2.8)));
	float arc = smoothstep(0.11, 0.01, arc_dist) * (0.45 + 0.55 * streak_2);

	// Gentle longitudinal cap fade to prevent hard quad clipping
	float end_fade = smoothstep(0.0, 0.04, uv.y) * smoothstep(1.0, 0.96, uv.y);

	vec3 hot_white = vec3(1.0, 0.99, 0.94);
	vec3 col = mix(beam_color.rgb, hot_white, clamp(core * 0.85, 0.0, 1.0));
	float alpha = clamp((halo * 0.72 + core * 0.95 + arc * 0.55) * end_fade * beam_color.a * fade_alpha, 0.0, 1.0);

	ALBEDO = col * intensity * energy * alpha;
	ALPHA = alpha;
}
