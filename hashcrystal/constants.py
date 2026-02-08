# Bit allocation constants (total: 128 bits)
class BitPositions:
    """Defines bit positions for all snowflake parameters."""

    # Structure parameters (14 bits)
    NUM_ARMS_START = 0
    NUM_ARMS_BITS = 2
    ARM_LENGTH_START = 2
    ARM_LENGTH_BITS = 8
    NUM_BRANCHES_START = 10
    NUM_BRANCHES_BITS = 2
    THICKNESS_START = 12
    THICKNESS_BITS = 2

    # Color parameters (30 bits: 10 bits per color)
    SPINE_COLOR_START = 14
    BRANCH_COLOR_START = 24
    DECORATION_COLOR_START = 34
    COLOR_BITS_PER_CHANNEL = 10

    # Decoration parameters (12 bits)
    CENTER_SIZE_START = 44
    CENTER_SIZE_BITS = 3
    TIP_STYLE_START = 47
    TIP_STYLE_BITS = 3
    CENTER_STYLE_START = 50
    CENTER_STYLE_BITS = 2
    SHOW_DECORATIONS_START = 52
    SHOW_DECORATIONS_BITS = 2
    SPINE_THICKNESS_MULT_START = 54
    SPINE_THICKNESS_MULT_BITS = 2

    # Branch genes start (72 bits remaining)
    BRANCH_GENES_START = 56


# Rendering constants
class RenderConfig:
    """Constants for rendering snowflakes."""

    DEFAULT_SIZE = 512
    ARM_LENGTH_FACTOR = 0.40  # 40% of size for good margins
    ARM_LENGTH_MIN_MULT = 0.5

    MIN_ARMS = 5
    MIN_BRANCHES = 3

    BASE_THICKNESS = 2.0
    THICKNESS_STEP = 0.5

    SPINE_THICKNESS_MIN = 0.8
    SPINE_THICKNESS_STEP = 0.15

    BRANCH_THICKNESS_MULT = 0.5
    BRANCH_THICKNESS_DECAY = 0.2
    BRANCH_LENGTH_BASE = 1.2
    BRANCH_LENGTH_DECAY = 0.3

    # Color ranges
    HUE_MIN = 180
    HUE_RANGE = 80  # 180-260° (blue to purple)
    SATURATION_MIN = 60
    SATURATION_RANGE = 40
    LIGHTNESS_MIN = 65
    LIGHTNESS_RANGE = 22

    # Branch angle constraints
    BRANCH_ANGLE_MIN = 15
    BRANCH_ANGLE_RANGE = 150  # 15° to 165°

    # Branch length range
    BRANCH_LENGTH_MIN_MULT = 0.25
    BRANCH_LENGTH_RANGE = 0.35  # 0.25-0.60

    CENTER_SIZE_MIN = 5
    CENTER_SIZE_STEP = 2

    BACKGROUND_COLOR = "#0b1220"
