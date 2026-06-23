import re
import base64
import os
from pathlib import Path


def extract_and_replace_base64_images(md_path: str, output_md_path: str = None):
    md_path = Path(md_path)
    if output_md_path is None:
        output_md_path = md_path.parent / (md_path.stem + "_converted" + md_path.suffix)
    else:
        output_md_path = Path(output_md_path)

    images_dir = md_path.parent / "images"
    images_dir.mkdir(exist_ok=True)

    content = md_path.read_text(encoding="utf-8")

    # Pattern: [imageN]: <data:image/TYPE;base64,DATA>
    definition_pattern = re.compile(
        r'^\[([^\]]+)\]:\s*<data:image/([^;]+);base64,([^>]+)>',
        re.MULTILINE
    )

    image_map = {}  # name -> (filename, extension)

    def save_image(match):
        name = match.group(1)
        ext = match.group(2).split("+")[0]  # strip e.g. "svg+xml" -> "svg"
        if ext == "jpeg":
            ext = "jpg"
        b64_data = match.group(3).strip()

        filename = f"{name}.{ext}"
        file_path = images_dir / filename

        try:
            img_bytes = base64.b64decode(b64_data)
            file_path.write_bytes(img_bytes)
            image_map[name] = filename
            print(f"  Saved: images/{filename}")
        except Exception as e:
            print(f"  ERROR decoding {name}: {e}")

        return ""  # remove definition line from content

    # Extract all images and remove their definition lines
    content = definition_pattern.sub(save_image, content)

    # Replace references ![][imageN] -> ![](images/imageN.ext)
    def replace_ref(match):
        alt = match.group(1)
        name = match.group(2)
        if name in image_map:
            return f"![{alt}](images/{image_map[name]})"
        return match.group(0)

    ref_pattern = re.compile(r'!\[([^\]]*)\]\[([^\]]+)\]')
    content = ref_pattern.sub(replace_ref, content)

    # Clean up blank lines left by removed definitions (collapse 3+ newlines to 2)
    content = re.sub(r'\n{3,}', '\n\n', content)

    output_md_path.write_text(content, encoding="utf-8")

    print(f"\nDone: {len(image_map)} images saved to '{images_dir}'")
    print(f"Output markdown: {output_md_path}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python base64_to_images.py <input.md> [output.md]")
        sys.exit(1)

    input_md = sys.argv[1]
    output_md = sys.argv[2] if len(sys.argv) > 2 else None
    extract_and_replace_base64_images(input_md, output_md)
