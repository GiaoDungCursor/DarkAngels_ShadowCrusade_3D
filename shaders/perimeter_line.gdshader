shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

uniform vec4 line_color : source_color = vec4(0.28, 0.92, 1.0, 0.92);
uniform float emission_boost : hint_range(0.5, 4.0) = 1.65;
uniform float flow_speed : hint_range(0.0, 5.0) = 1.4;
uniform float dash_freq : hint_range(0.0, 12.0) = 2.0;
uniform float dash_strength : hint_range(0.0, 0.8) = 0.22;

void fragment() {
	// Crisp bright core across ribbon width (V) with soft holographic halo
	float center_dist = abs(UV.y - 0.5) * 2.0;
	float core = 1.0 - smoothstep(0.0, 0.34, center_dist);
	float halo = (1.0 - smoothstep(0.18, 1.0, center_dist)) * 0.45;
	float profile = clamp(core + halo, 0.0, 1.0);

	// Subtle animated shimmer along ribbon length (U)
	float wave = 0.5 + 0.5 * sin((UV.x * dash_freq * 6.2831853) - (TIME * flow_speed * 2.4));
	float pulse = 0.88 + 0.12 * sin(TIME * 3.1);
	float dash_mask = mix(1.0 - dash_strength, 1.0, wave);

	float boost = mix(1.0, emission_boost, core) * pulse;
	ALBEDO = line_color.rgb * boost;
	ALPHA = line_color.a * profile * dash_mask;
}
