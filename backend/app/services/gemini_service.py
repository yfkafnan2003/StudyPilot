import asyncio

from google import genai
from google.genai.errors import ServerError

from app.db.database import settings


client = genai.Client(api_key=settings.GEMINI_API_KEY)


async def generate_text(prompt: str) -> str:
    for attempt in range(3):
        try:
            response = await client.aio.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
            )

            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")

            return response.text.strip()

        except ServerError as exc:
            if exc.code != 503 or attempt == 2:
                raise

            await asyncio.sleep(2 * (attempt + 1))

    raise RuntimeError("Gemini generation failed after retries.")
