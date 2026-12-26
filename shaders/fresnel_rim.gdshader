shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back;

uniform vec4 rim_color : source_color = vec4(0.35, 0.88, 1.0, 1.0);
uniform float rim_power : hint_range(1.0, 6.0) = 3.2;
uniform float rim_strength : hint_range(0.0, 1.0) = 0.24;

void fragment() {
	float ndv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fresnel = pow(1.0 - ndv, rim_power) * rim_strength;
	ALBEDO = rim_color.rgb * fresnel;
	ALPHA = clamp(fresnel, 0.0, 1.0);
}
