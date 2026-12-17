
from pathlib import Path
from io import BytesIO

from pypdf import PdfReader
from docx import Document
from openpyxl import load_workbook


def extract_text_from_document(
    file_content: bytes,
    filename: str
) -> str:
    """
    Extrae texto de archivos PDF, Word, Excel y Markdown.
    """

    extension = Path(filename).suffix.lower()

    try:
        if extension == ".pdf":
            reader = PdfReader(BytesIO(file_content))

            text = "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

        elif extension == ".docx":
            document = Document(BytesIO(file_content))

            text = "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )

            for table in document.tables:
                for row in table.rows:
                    text += "\n" + " | ".join(
                        cell.text for cell in row.cells
                    )

        elif extension == ".xlsx":
            workbook = load_workbook(
                BytesIO(file_content),
                data_only=True
            )

            content = []

            for sheet in workbook.worksheets:
                content.append(f"\nHOJA: {sheet.title}")

                for row in sheet.iter_rows(values_only=True):
                    values = [
                        str(value)
                        for value in row
                        if value is not None
                    ]

                    if values:
                        content.append(" | ".join(values))

            text = "\n".join(content)

        elif extension == ".md":
            text = file_content.decode("utf-8-sig")

        else:
            raise ValueError(
                f"Formato no soportado: {extension}"
            )

        if not text.strip():
            raise ValueError(
                "No se encontró texto en el documento."
            )

        return text

    except Exception as error:
        raise ValueError(
            f"No se pudo procesar el archivo {filename}: {error}"
        ) from error
