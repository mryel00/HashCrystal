from dataclasses import dataclass
from typing import List

from .constants import RenderConfig


@dataclass
class HSLColor:
    """Represents an HSL color."""

    hue: int
    saturation: int
    lightness: int

    def to_css(self) -> str:
        """Convert to CSS HSL string."""
        return f"hsl({self.hue}, {self.saturation}%, {self.lightness}%)"


@dataclass
class BranchGene:
    """Represents genetic information for a single branch."""

    value: int
    bit_count: int

    def extract_angle_bits(self) -> tuple[int, int]:
        """Extract bits for branch angle (40% of total). Returns (value, bit_count)."""
        angle_bits = max(5, self.bit_count * 2 // 5)
        return self.value & ((1 << angle_bits) - 1), angle_bits

    def extract_length_bits(self) -> tuple[int, int]:
        """Extract bits for branch length (50% of total). Returns (value, bit_count)."""
        angle_bits = max(5, self.bit_count * 2 // 5)
        length_bits = max(6, self.bit_count // 2)
        return (self.value >> angle_bits) & ((1 << length_bits) - 1), length_bits

    def get_decoration_type(self) -> int:
        """Get decoration type for this branch (0-3 using 2 highest bits)."""
        if self.bit_count >= 2:
            return (self.value >> (self.bit_count - 2)) & 0x03
        elif self.bit_count == 1:
            return (self.value >> (self.bit_count - 1)) & 0x01
        return 0


class BitReader:
    """Helper class for reading bits from a hash."""

    def __init__(self, hash_bytes: bytes):
        """Initialize with hash bytes and convert to bit array."""
        self.bits: List[int] = []
        for byte in hash_bytes:
            for i in range(7, -1, -1):
                self.bits.append((byte >> i) & 1)

    def read(self, start: int, count: int) -> int:
        """Extract 'count' bits starting at position 'start' and convert to integer."""
        value = 0
        for i in range(count):
            if start + i < len(self.bits):
                value = (value << 1) | self.bits[start + i]
        return value

    def read_normalized(self, start: int, count: int) -> float:
        """Read bits and normalize to 0.0-1.0 range."""
        value = self.read(start, count)
        max_value = (1 << count) - 1
        return value / max_value if max_value > 0 else 0.0


class ColorExtractor:
    """Helper class for extracting HSL colors from bits."""

    @staticmethod
    def extract_hsl(bit_reader: BitReader, start_pos: int) -> HSLColor:
        """Extract HSL color from 10 bits (7 for hue, 2 for saturation, 1 for lightness)."""
        hue_bits = bit_reader.read(start_pos, 7)
        sat_bits = bit_reader.read(start_pos + 7, 2)
        light_bits = bit_reader.read(start_pos + 9, 1)

        hue = RenderConfig.HUE_MIN + int((hue_bits / 127.0) * RenderConfig.HUE_RANGE)
        saturation = RenderConfig.SATURATION_MIN + (sat_bits * 13)
        lightness = RenderConfig.LIGHTNESS_MIN + (
            light_bits * RenderConfig.LIGHTNESS_RANGE
        )

        return HSLColor(hue, int(saturation), int(lightness))
