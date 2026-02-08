import hashlib
import math
from typing import List

from .constants import BitPositions, RenderConfig
from .utils import BitReader, BranchGene, ColorExtractor, HSLColor


class SnowflakeGenerator:
    """Generates SVG snowflakes from NixOS configuration hashes."""

    def __init__(self, hash_string: str, size: int = RenderConfig.DEFAULT_SIZE):
        self.hash_string = hash_string
        self.size = size
        self.center = size / 2

        # Hash the input with MD5 to amplify variation (128 bits)
        md5_hash = hashlib.md5(hash_string.encode()).digest()
        self.bit_reader = BitReader(md5_hash)

    def generate_svg(self) -> str:
        """Generate the complete SVG snowflake."""
        params = self._extract_parameters()

        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {self.size} {self.size}" '
            f'style="background:{RenderConfig.BACKGROUND_COLOR}">',
            self._create_definitions(),
        ]

        # Draw in layers: spines, branches, decorations
        num_arms = params["num_arms"]
        for layer_method in [
            self._draw_spine,
            self._draw_branches,
            self._draw_decorations,
        ]:
            for i in range(num_arms):
                angle = (360 / num_arms) * i
                svg_parts.append(self._create_arm_group(angle, layer_method, params))

        # Center decoration (drawn last, on top of everything)
        self._render_center(svg_parts, params)

        svg_parts.append("</svg>")
        return "\n".join(svg_parts)

    def _create_definitions(self) -> str:
        """Create SVG definitions for reusable elements."""
        return (
            "<defs>"
            '<polygon id="hex" points="0,-2 1.732,-1 1.732,1 0,2 -1.732,1 -1.732,-1" />'
            "</defs>"
        )

    def _create_arm_group(self, angle: float, draw_method, params: dict) -> str:
        """Create an SVG group for one arm at the given angle."""
        parts = [
            f'<g transform="translate({self.center},{self.center}) rotate({angle})">'
        ]
        draw_method(parts, params)
        parts.append("</g>")
        return "\n".join(parts)

    def _extract_parameters(self) -> dict:
        """Extract all snowflake parameters from the hash bits (128 bits total)."""
        bp = BitPositions
        br = self.bit_reader

        params = {
            # Structure
            "num_arms": br.read(bp.NUM_ARMS_START, bp.NUM_ARMS_BITS)
            + RenderConfig.MIN_ARMS,
            "num_branches": br.read(bp.NUM_BRANCHES_START, bp.NUM_BRANCHES_BITS)
            + RenderConfig.MIN_BRANCHES,
            "thickness": RenderConfig.BASE_THICKNESS
            + (
                br.read(bp.THICKNESS_START, bp.THICKNESS_BITS)
                * RenderConfig.THICKNESS_STEP
            ),
            # Colors
            "spine_color": ColorExtractor.extract_hsl(
                br, bp.SPINE_COLOR_START
            ).to_css(),
            "branch_color": ColorExtractor.extract_hsl(
                br, bp.BRANCH_COLOR_START
            ).to_css(),
            "decoration_color": ColorExtractor.extract_hsl(
                br, bp.DECORATION_COLOR_START
            ).to_css(),
            # Decorations
            "center_size": RenderConfig.CENTER_SIZE_MIN
            + (
                br.read(bp.CENTER_SIZE_START, bp.CENTER_SIZE_BITS)
                * RenderConfig.CENTER_SIZE_STEP
            ),
            "tip_style": br.read(bp.TIP_STYLE_START, bp.TIP_STYLE_BITS),
            "center_style": br.read(bp.CENTER_STYLE_START, bp.CENTER_STYLE_BITS),
            "show_decorations": br.read(
                bp.SHOW_DECORATIONS_START, bp.SHOW_DECORATIONS_BITS
            ),
            "spine_thickness_mult": RenderConfig.SPINE_THICKNESS_MIN
            + (
                br.read(bp.SPINE_THICKNESS_MULT_START, bp.SPINE_THICKNESS_MULT_BITS)
                * RenderConfig.SPINE_THICKNESS_STEP
            ),
        }

        # Calculate arm length
        max_arm_len = self.size * RenderConfig.ARM_LENGTH_FACTOR
        arm_length_norm = br.read_normalized(bp.ARM_LENGTH_START, bp.ARM_LENGTH_BITS)
        params["arm_length"] = arm_length_norm * max_arm_len * 0.5 + max_arm_len * 0.5

        # Extract branch genes
        params["branch_genes"] = self._extract_branch_genes(params["num_branches"])

        return params

    def _extract_branch_genes(self, num_branches: int) -> List[BranchGene]:
        """Extract genetic information for all branches."""
        remaining_bits = 72  # 128 - 56 = 72 bits for branch genes
        base_bits_per_branch = remaining_bits // num_branches
        extra_bits = remaining_bits % num_branches

        genes = []
        bit_position = BitPositions.BRANCH_GENES_START

        for i in range(num_branches):
            bits_for_this_branch = base_bits_per_branch + (1 if i < extra_bits else 0)
            gene_value = self.bit_reader.read(bit_position, bits_for_this_branch)
            genes.append(BranchGene(gene_value, bits_for_this_branch))
            bit_position += bits_for_this_branch

        return genes

    def _draw_spine(self, svg: List[str], params: dict):
        """Draw the spine of one arm."""
        arm_len = params["arm_length"]
        thickness = params["thickness"] * params["spine_thickness_mult"]

        svg.append(
            f'<line x1="0" y1="0" x2="0" y2="{-arm_len}" '
            f'stroke="{params["spine_color"]}" stroke-width="{thickness}" '
            f'stroke-linecap="round" opacity="1.0" />'
        )

    def _draw_branches(self, svg: List[str], params: dict):
        """Draw all branches along the spine of one arm."""
        arm_len = params["arm_length"]
        thickness = params["thickness"]
        branch_color = params["branch_color"]
        num_branches = params["num_branches"]
        branch_genes = params["branch_genes"]

        for i in range(num_branches):
            gene = branch_genes[i]
            pos = (i + 1) / (num_branches + 1)
            y_pos = -arm_len * pos

            # Extract branch parameters from gene
            angle_raw, angle_bits = gene.extract_angle_bits()
            length_raw, length_bits = gene.extract_length_bits()

            # Calculate branch angle (15° - 165°)
            angle_max = (1 << angle_bits) - 1
            branch_angle = (
                RenderConfig.BRANCH_ANGLE_MIN
                + (angle_raw / angle_max) * RenderConfig.BRANCH_ANGLE_RANGE
            )

            # Calculate branch length
            length_max = (1 << length_bits) - 1
            length_mult = (
                RenderConfig.BRANCH_LENGTH_MIN_MULT
                + (length_raw / length_max) * RenderConfig.BRANCH_LENGTH_RANGE
            )
            branch_len = (
                arm_len
                * length_mult
                * (
                    RenderConfig.BRANCH_LENGTH_BASE
                    - pos * RenderConfig.BRANCH_LENGTH_DECAY
                )
            )

            # Branch thickness tapers toward tip
            branch_thickness = (
                thickness
                * RenderConfig.BRANCH_THICKNESS_MULT
                * (1.1 - pos * RenderConfig.BRANCH_THICKNESS_DECAY)
            )

            # Calculate branch endpoints
            branch_x = branch_len * math.sin(math.radians(branch_angle))
            branch_y = y_pos - branch_len * math.cos(math.radians(branch_angle))

            # Draw symmetric branches
            self._draw_branch_pair(
                svg, y_pos, branch_x, branch_y, branch_color, branch_thickness
            )

    def _draw_branch_pair(
        self,
        svg: List[str],
        y_pos: float,
        branch_x: float,
        branch_y: float,
        color: str,
        thickness: float,
    ):
        """Draw a pair of symmetric branches."""
        for x_mult in [1, -1]:
            svg.append(
                f'<line x1="0" y1="{y_pos}" x2="{x_mult * branch_x}" y2="{branch_y}" '
                f'stroke="{color}" stroke-width="{thickness}" '
                f'stroke-linecap="round" opacity="1.0" />'
            )

    def _draw_decorations(self, svg: List[str], params: dict):
        """Draw decorations along the spine and tip of one arm."""
        arm_len = params["arm_length"]
        decoration_color = params["decoration_color"]
        num_branches = params["num_branches"]
        branch_genes = params["branch_genes"]

        # Draw decorations at branch points - each branch always has a decoration
        for i in range(num_branches):
            gene = branch_genes[i]
            pos = (i + 1) / (num_branches + 1)
            y_pos = -arm_len * pos

            # Get decoration type from gene (0-3)
            decoration_type = gene.get_decoration_type()

            # Render decoration based on type
            if decoration_type == 0:
                # Small circle
                svg.append(
                    f'<circle cx="0" cy="{y_pos}" r="2.5" '
                    f'fill="{decoration_color}" opacity="1.0" />'
                )
            elif decoration_type == 1:
                # Medium circle
                svg.append(
                    f'<circle cx="0" cy="{y_pos}" r="3.5" '
                    f'fill="{decoration_color}" opacity="1.0" />'
                )
            elif decoration_type == 2:
                # Hexagon
                svg.append(
                    f'<use href="#hex" transform="translate(0,{y_pos}) scale(2)" '
                    f'fill="{decoration_color}" opacity="1.0" />'
                )
            else:  # decoration_type == 3
                # Double circle (ring + dot)
                svg.append(
                    f'<circle cx="0" cy="{y_pos}" r="4" fill="none" '
                    f'stroke="{decoration_color}" stroke-width="1.2" opacity="1.0" />'
                )
                svg.append(
                    f'<circle cx="0" cy="{y_pos}" r="1.5" '
                    f'fill="{decoration_color}" opacity="1.0" />'
                )

        # Tip decoration
        self._render_tip(svg, params, arm_len, decoration_color)

    def _render_tip(self, svg: List[str], params: dict, arm_len: float, color: str):
        """Render tip decoration based on tip style (8 styles)."""
        tip_style = params["tip_style"]
        tip_y = -arm_len

        tip_renderers = {
            0: lambda: self._render_circle_tip(svg, tip_y, color, 4.5),
            1: lambda: self._render_triangle_tip(svg, tip_y, color, 7),
            2: lambda: self._render_hexagon_tip(svg, tip_y, color, 5),
            3: lambda: self._render_star_tip(svg, tip_y, color, 7),
            4: lambda: self._render_double_circle_tip(svg, tip_y, color),
            5: lambda: self._render_triple_circles_tip(svg, tip_y, color),
            6: lambda: self._render_pentagon_tip(svg, tip_y, color, 5.5),
            7: lambda: self._render_mini_snowflake_tip(svg, tip_y, color, 6),
        }

        tip_renderers.get(tip_style, lambda: None)()

    def _render_circle_tip(self, svg: List[str], y: float, color: str, radius: float):
        """Render a simple circle tip."""
        svg.append(
            f'<circle cx="0" cy="{y}" r="{radius}" fill="{color}" opacity="1.0" />'
        )

    def _render_triangle_tip(self, svg: List[str], y: float, color: str, size: float):
        """Render a triangle tip."""
        svg.append(
            f'<path d="M 0 {y-size} L {size*0.6} {y+size*0.4} '
            f'L {-size*0.6} {y+size*0.4} Z" fill="{color}" opacity="1.0" />'
        )

    def _render_hexagon_tip(self, svg: List[str], y: float, color: str, size: float):
        """Render a hexagon tip."""
        svg.append(
            f'<polygon points="0,{y-size} {size*0.866},{y-size*0.5} '
            f"{size*0.866},{y+size*0.5} 0,{y+size} "
            f'{-size*0.866},{y+size*0.5} {-size*0.866},{y-size*0.5}" '
            f'fill="{color}" opacity="1.0" />'
        )

    def _render_star_tip(self, svg: List[str], y: float, color: str, size: float):
        """Render an 8-point star tip."""
        svg.append(
            f'<path d="M 0 {y-size} L {size*0.25} {y-size*0.3} '
            f"L {size*0.7} {y} L {size*0.25} {y+size*0.3} "
            f"L 0 {y+size} L {-size*0.25} {y+size*0.3} "
            f'L {-size*0.7} {y} L {-size*0.25} {y-size*0.3} Z" '
            f'fill="{color}" opacity="1.0" />'
        )

    def _render_double_circle_tip(self, svg: List[str], y: float, color: str):
        """Render a double circle tip."""
        svg.append(
            f'<circle cx="0" cy="{y}" r="6" fill="none" '
            f'stroke="{color}" stroke-width="1.5" opacity="1.0" />'
        )
        svg.append(f'<circle cx="0" cy="{y}" r="3" fill="{color}" opacity="1.0" />')

    def _render_triple_circles_tip(self, svg: List[str], y: float, color: str):
        """Render a triple circles tip."""
        svg.append(f'<circle cx="0" cy="{y-4}" r="3" fill="{color}" opacity="1.0" />')
        svg.append(
            f'<circle cx="-3.5" cy="{y+2}" r="2.5" fill="{color}" opacity="1.0" />'
        )
        svg.append(
            f'<circle cx="3.5" cy="{y+2}" r="2.5" fill="{color}" opacity="1.0" />'
        )

    def _render_pentagon_tip(self, svg: List[str], y: float, color: str, size: float):
        """Render a pentagon tip."""
        points = []
        for j in range(5):
            angle = j * 72 - 90
            x = size * math.cos(math.radians(angle))
            point_y = y + size * math.sin(math.radians(angle))
            points.append(f"{x},{point_y}")
        svg.append(
            f'<polygon points="{" ".join(points)}" fill="{color}" opacity="1.0" />'
        )

    def _render_mini_snowflake_tip(
        self, svg: List[str], y: float, color: str, size: float
    ):
        """Render a mini snowflake tip."""
        for angle in [0, 60, 120]:
            x = size * math.sin(math.radians(angle))
            point_y = y - size * math.cos(math.radians(angle))
            svg.append(
                f'<line x1="0" y1="{y}" x2="{x}" y2="{point_y}" '
                f'stroke="{color}" stroke-width="2" opacity="1.0" />'
            )
            svg.append(
                f'<line x1="0" y1="{y}" x2="{-x}" y2="{point_y}" '
                f'stroke="{color}" stroke-width="2" opacity="1.0" />'
            )

    def _render_center(self, svg: List[str], params: dict):
        """Render center decoration based on center style (4 styles)."""
        center_style = params["center_style"]
        center_size = params["center_size"]
        color = params["decoration_color"]
        cx = self.center
        cy = self.center

        center_renderers = {
            0: lambda: svg.append(
                f'<circle cx="{cx}" cy="{cy}" r="{center_size}" fill="{color}" />'
            ),
            1: lambda: self._render_hexagon_center(svg, cx, cy, center_size, color),
            2: lambda: self._render_pentagon_center(svg, cx, cy, center_size, color),
            3: lambda: self._render_star_center(svg, cx, cy, center_size, color),
        }

        center_renderers.get(center_style, lambda: None)()

    def _render_hexagon_center(
        self, svg: List[str], cx: float, cy: float, size: float, color: str
    ):
        """Render a hexagon center."""
        points = []
        for j in range(6):
            angle = j * 60
            x = cx + size * math.cos(math.radians(angle))
            y = cy + size * math.sin(math.radians(angle))
            points.append(f"{x},{y}")
        svg.append(f'<polygon points="{" ".join(points)}" fill="{color}" />')

    def _render_pentagon_center(
        self, svg: List[str], cx: float, cy: float, size: float, color: str
    ):
        """Render a pentagon center."""
        points = []
        for j in range(5):
            angle = j * 72 - 90
            x = cx + size * math.cos(math.radians(angle))
            y = cy + size * math.sin(math.radians(angle))
            points.append(f"{x},{y}")
        svg.append(f'<polygon points="{" ".join(points)}" fill="{color}" />')

    def _render_star_center(
        self, svg: List[str], cx: float, cy: float, size: float, color: str
    ):
        """Render a star center."""
        inner_radius = size * 0.5
        all_points = []
        for j in range(6):
            # Outer point
            angle_outer = j * 60
            x_outer = cx + size * math.cos(math.radians(angle_outer))
            y_outer = cy + size * math.sin(math.radians(angle_outer))
            all_points.append(f"{x_outer},{y_outer}")

            # Inner point
            angle_inner = j * 60 + 30
            x_inner = cx + inner_radius * math.cos(math.radians(angle_inner))
            y_inner = cy + inner_radius * math.sin(math.radians(angle_inner))
            all_points.append(f"{x_inner},{y_inner}")

        svg.append(f'<polygon points="{" ".join(all_points)}" fill="{color}" />')
