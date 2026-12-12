"""ZIP subtype identification.
The ZIP carver's end finder and validator stay in the core; this module only
looks at the archive's entry names to decide which user-visible type a ZIP
really is. The order matters: an APK also contains a JAR manifest, so APK
must be tested before JAR.
"""

import io
import zipfile

from .carver import IDENTIFIERS


def identify_zip(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())

            if "[Content_Types].xml" in names:
                if any(name.startswith("word/") for name in names):
                    return "docx"
                if any(name.startswith("xl/") for name in names):
                    return "xlsx"
                if any(name.startswith("ppt/") for name in names):
                    return "pptx"

            if "mimetype" in names:
                try:
                    mimetype = zf.read("mimetype")
                except (KeyError, zipfile.BadZipFile):
                    mimetype = b""
                if mimetype.startswith(b"application/vnd.oasis.opendocument.text"):
                    return "odt"

            if "AndroidManifest.xml" in names and any(name.endswith(".dex") for name in names):
                return "apk"

            if "META-INF/MANIFEST.MF" in names:
                return "jar"

    except (zipfile.BadZipFile, OSError, ValueError):
        pass

    return "zip"


IDENTIFIERS["zip"] = identify_zip
