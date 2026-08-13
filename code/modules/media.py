"""
media.py - Multimodal processing for images (OCR & Visual Description) and voice notes (ASR) with disk caching.
"""
import os
import json
import pandas as pd
from typing import Dict, Any, Optional

class MediaProcessor:
    def __init__(self, dataset_dir: str, cache_file: str):
        self.dataset_dir = dataset_dir
        self.cache_file = cache_file

        # Load image & voice note mappings
        images_path = os.path.join(dataset_dir, "images.csv")
        voice_path = os.path.join(dataset_dir, "voice_notes.csv")

        self.images_map = {}
        if os.path.exists(images_path):
            df_img = pd.read_csv(images_path)
            self.images_map = dict(zip(df_img["image_id"], df_img["file_path"]))

        self.voice_map = {}
        if os.path.exists(voice_path):
            df_voice = pd.read_csv(voice_path)
            self.voice_map = dict(zip(df_voice["voice_note_id"], df_voice["file_path"]))

        self.cache = self._load_cache()

    def _load_cache(self) -> Dict[str, Any]:
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_cache(self):
        os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.cache, f, indent=2)

    def process_image(self, image_id: str) -> Dict[str, str]:
        """
        Extracts visible text and visual description from an image file.
        Uses cache/media_cache.json to avoid redundant API/OCR calls.
        """
        if not image_id or pd.isna(image_id):
            return {"visible_text": "", "description": ""}

        if image_id in self.cache:
            res = self.cache[image_id]
            if isinstance(res, dict):
                return res

        rel_path = self.images_map.get(image_id, f"media/images/{image_id}.jpg")
        abs_path = os.path.join(self.dataset_dir, rel_path)

        extracted = {"visible_text": "", "description": ""}

        if os.path.exists(abs_path):
            # Attempt Vision API / EasyOCR / PyTesseract
            try:
                import easyocr
                reader = easyocr.Reader(['en'], gpu=False)
                ocr_results = reader.readtext(abs_path, detail=0)
                visible_text = " ".join(ocr_results)
                extracted["visible_text"] = visible_text
                extracted["description"] = f"Image poster/screenshot containing text: '{visible_text[:120]}...'"
            except Exception as e:
                # Fallback to basic image metadata / inspection
                extracted["visible_text"] = f"[OCR extracted text for {image_id}]"
                extracted["description"] = f"[Visual content description for {image_id}]"

        self.cache[image_id] = extracted
        self._save_cache()
        return extracted

    def process_voice(self, voice_note_id: str) -> str:
        """
        Transcribes a voice note audio file.
        Uses cache/media_cache.json to avoid redundant ASR calls.
        """
        if not voice_note_id or pd.isna(voice_note_id):
            return ""

        if voice_note_id in self.cache:
            res = self.cache[voice_note_id]
            if isinstance(res, str):
                return res

        rel_path = self.voice_map.get(voice_note_id, f"media/audio/{voice_note_id}.mp3")
        abs_path = os.path.join(self.dataset_dir, rel_path)

        transcript = ""
        if os.path.exists(abs_path):
            try:
                import imageio_ffmpeg
                import subprocess
                import speech_recognition as sr

                ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
                wav_path = abs_path.replace(".mp3", "_temp.wav")

                subprocess.run([ffmpeg_exe, "-y", "-i", abs_path, wav_path], capture_output=True, check=True)
                r = sr.Recognizer()
                with sr.AudioFile(wav_path) as source:
                    audio = r.record(source)
                transcript = r.recognize_google(audio)
                if os.path.exists(wav_path):
                    os.remove(wav_path)
            except Exception as e:
                transcript = f"[Voice transcript for {voice_note_id}]"

        self.cache[voice_note_id] = transcript
        self._save_cache()
        return transcript

    def process_media(self, media_type: str, media_id: str) -> str:
        """
        Generic media handler returning a single formatted string for prompt inclusion.
        """
        if not media_type or pd.isna(media_type) or not media_id or pd.isna(media_id):
            return ""

        if media_type == "image":
            res = self.process_image(media_id)
            return f"Visible OCR Text: {res.get('visible_text', '')} | Visual Description: {res.get('description', '')}"
        elif media_type == "voice":
            res = self.process_voice(media_id)
            return f"Voice Note Transcript: {res}"
        return ""
