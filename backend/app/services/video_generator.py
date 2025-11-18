"""
Video generation service for creating podcast videos
"""

import os
import numpy as np
from pathlib import Path
import structlog
from PIL import Image, ImageDraw, ImageFont

from app.config import get_settings
from app.database import async_session_maker
from app.models.episode import Episode
from app.models.video import GeneratedVideo, RenderStatus
from app.models.clip import Clip
from app.models.transcription import TranscriptionWord
from app.services.storage import StorageService

settings = get_settings()
logger = structlog.get_logger()


class VideoGenerator:
    """Generate videos from podcast audio with visualizations"""

    def __init__(self):
        self.storage = StorageService()
        self.default_font = "DejaVuSans"

    async def render_full_video(self, video_id: int):
        """Render a full episode video"""
        logger.info("Starting video render", video_id=video_id)

        async with async_session_maker() as db:
            from sqlalchemy import select

            # Get video and episode
            result = await db.execute(
                select(GeneratedVideo).where(GeneratedVideo.id == video_id)
            )
            video = result.scalar_one_or_none()

            if not video:
                logger.error("Video not found", video_id=video_id)
                return

            result = await db.execute(
                select(Episode).where(Episode.id == video.episode_id)
            )
            episode = result.scalar_one_or_none()

            if not episode or not episode.audio_local_path:
                video.render_status = RenderStatus.FAILED.value
                video.render_error = "Episode audio not found"
                await db.commit()
                return

            try:
                # Update status
                video.render_status = RenderStatus.RENDERING.value
                await db.commit()

                # Generate video
                output_path = self.storage.get_video_path(
                    episode.id,
                    video.video_type,
                    video.video_format
                )

                await self._render_video(
                    audio_path=episode.audio_local_path,
                    output_path=output_path,
                    width=video.width,
                    height=video.height,
                    visual_style=video.visual_style,
                    style_config=video.style_config or {},
                    episode_title=episode.title,
                    video_id=video_id
                )

                # Update video record
                video.file_path = output_path
                video.file_size = self.storage.get_file_size(output_path)
                video.render_status = RenderStatus.COMPLETED.value
                video.render_progress = 100

                # Generate thumbnail
                thumb_path = await self._generate_thumbnail(
                    output_path,
                    video.width,
                    video.height
                )
                video.thumbnail_path = thumb_path

                await db.commit()

                logger.info("Video render completed", video_id=video_id)

            except Exception as e:
                logger.exception("Video render failed", video_id=video_id)
                video.render_status = RenderStatus.FAILED.value
                video.render_error = str(e)
                await db.commit()

    async def generate_clip(self, clip_id: int):
        """Generate a short clip video"""
        logger.info("Generating clip", clip_id=clip_id)

        async with async_session_maker() as db:
            from sqlalchemy import select

            # Get clip and episode
            result = await db.execute(
                select(Clip).where(Clip.id == clip_id)
            )
            clip = result.scalar_one_or_none()

            if not clip:
                logger.error("Clip not found", clip_id=clip_id)
                return

            result = await db.execute(
                select(Episode).where(Episode.id == clip.episode_id)
            )
            episode = result.scalar_one_or_none()

            if not episode or not episode.audio_local_path:
                clip.render_status = "failed"
                await db.commit()
                return

            try:
                clip.render_status = "rendering"
                await db.commit()

                # Determine dimensions for clip format
                if clip.video_format == "portrait":
                    width, height = 1080, 1920
                elif clip.video_format == "square":
                    width, height = 1080, 1080
                else:
                    width, height = 1920, 1080

                output_path = self.storage.get_clip_path(episode.id, clip.id)

                await self._render_clip(
                    audio_path=episode.audio_local_path,
                    output_path=output_path,
                    start_time=clip.start_time,
                    end_time=clip.end_time,
                    width=width,
                    height=height,
                    title=clip.title,
                    caption=clip.caption_text
                )

                # Update clip record
                clip.video_path = output_path
                clip.file_size = self.storage.get_file_size(output_path)
                clip.duration = clip.end_time - clip.start_time
                clip.render_status = "completed"

                # Generate thumbnail
                thumb_path = self.storage.get_thumbnail_path("clip", clip.id)
                await self._generate_thumbnail(output_path, width, height, thumb_path)
                clip.thumbnail_path = thumb_path

                await db.commit()

                logger.info("Clip generated", clip_id=clip_id)

            except Exception as e:
                logger.exception("Clip generation failed", clip_id=clip_id)
                clip.render_status = "failed"
                await db.commit()

    async def _render_video(
        self,
        audio_path: str,
        output_path: str,
        width: int,
        height: int,
        visual_style: str,
        style_config: dict,
        episode_title: str,
        video_id: int
    ):
        """Render video with moviepy"""
        from moviepy.editor import (
            AudioFileClip, ColorClip, TextClip, CompositeVideoClip
        )

        # Load audio
        audio = AudioFileClip(audio_path)
        duration = audio.duration

        # Create background
        bg_color = style_config.get("background_color", "#1a1a1a")
        bg_color_rgb = self._hex_to_rgb(bg_color)
        background = ColorClip(size=(width, height), color=bg_color_rgb, duration=duration)

        # Create title text
        text_color = style_config.get("text_color", "#ffffff")
        try:
            title_clip = TextClip(
                episode_title[:50],
                fontsize=48,
                color=text_color,
                font=self.default_font,
                size=(width - 100, None),
                method='caption'
            ).set_position(('center', 100)).set_duration(duration)
        except Exception:
            # Fallback if font not available
            title_clip = None

        # Create waveform visualization
        waveform_clip = await self._create_waveform_visualization(
            audio_path,
            width,
            height,
            duration,
            style_config
        )

        # Composite all elements
        clips = [background]
        if waveform_clip:
            clips.append(waveform_clip)
        if title_clip:
            clips.append(title_clip)

        video = CompositeVideoClip(clips)
        video = video.set_audio(audio)

        # Render
        video.write_videofile(
            output_path,
            fps=30,
            codec='libx264',
            audio_codec='aac',
            preset='medium',
            threads=4
        )

        # Cleanup
        audio.close()
        video.close()

    async def _render_clip(
        self,
        audio_path: str,
        output_path: str,
        start_time: float,
        end_time: float,
        width: int,
        height: int,
        title: str,
        caption: str = None
    ):
        """Render a short clip with captions"""
        from moviepy.editor import (
            AudioFileClip, ColorClip, TextClip, CompositeVideoClip
        )

        # Load and trim audio
        audio = AudioFileClip(audio_path).subclip(start_time, end_time)
        duration = audio.duration

        # Create background
        background = ColorClip(
            size=(width, height),
            color=(26, 26, 26),
            duration=duration
        )

        clips = [background]

        # Add title at top
        try:
            title_clip = TextClip(
                title[:80],
                fontsize=36 if width < 1200 else 48,
                color='white',
                font=self.default_font,
                size=(width - 80, None),
                method='caption'
            ).set_position(('center', 80)).set_duration(duration)
            clips.append(title_clip)
        except Exception:
            pass

        # Add caption at bottom if provided
        if caption:
            try:
                caption_clip = TextClip(
                    caption[:200],
                    fontsize=28 if width < 1200 else 36,
                    color='white',
                    font=self.default_font,
                    size=(width - 80, None),
                    method='caption'
                ).set_position(('center', height - 200)).set_duration(duration)
                clips.append(caption_clip)
            except Exception:
                pass

        # Composite
        video = CompositeVideoClip(clips)
        video = video.set_audio(audio)

        # Render
        video.write_videofile(
            output_path,
            fps=30,
            codec='libx264',
            audio_codec='aac',
            preset='fast',
            threads=4
        )

        audio.close()
        video.close()

    async def _create_waveform_visualization(
        self,
        audio_path: str,
        width: int,
        height: int,
        duration: float,
        style_config: dict
    ):
        """Create animated waveform visualization"""
        try:
            from moviepy.editor import ImageClip
            import librosa

            # Load audio for visualization
            y, sr = librosa.load(audio_path, sr=22050, mono=True)

            # Create waveform image
            waveform_height = height // 3
            waveform_width = width - 100

            # Downsample for visualization
            samples_per_pixel = len(y) // waveform_width
            waveform_data = []

            for i in range(waveform_width):
                start = i * samples_per_pixel
                end = start + samples_per_pixel
                if end <= len(y):
                    chunk = y[start:end]
                    waveform_data.append(np.abs(chunk).mean())
                else:
                    waveform_data.append(0)

            waveform_data = np.array(waveform_data)
            waveform_data = waveform_data / (waveform_data.max() + 1e-6)

            # Create image
            img = Image.new('RGBA', (waveform_width, waveform_height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            waveform_color = style_config.get("waveform_color", "#00ff00")
            color_rgb = self._hex_to_rgb(waveform_color)

            center_y = waveform_height // 2
            for i, value in enumerate(waveform_data):
                bar_height = int(value * center_y * 0.9)
                draw.line(
                    [(i, center_y - bar_height), (i, center_y + bar_height)],
                    fill=color_rgb,
                    width=1
                )

            # Save temp image
            temp_path = self.storage.get_temp_path(f"waveform_{id(self)}.png")
            img.save(temp_path)

            # Create clip
            waveform_clip = ImageClip(temp_path).set_duration(duration)
            waveform_clip = waveform_clip.set_position(('center', 'center'))

            return waveform_clip

        except Exception as e:
            logger.warning("Could not create waveform", error=str(e))
            return None

    async def _generate_thumbnail(
        self,
        video_path: str,
        width: int,
        height: int,
        output_path: str = None
    ) -> str:
        """Generate thumbnail from video"""
        try:
            from moviepy.editor import VideoFileClip

            if not output_path:
                output_path = video_path.replace('.mp4', '_thumb.jpg')

            video = VideoFileClip(video_path)
            # Get frame at 10% of duration
            t = video.duration * 0.1
            frame = video.get_frame(t)

            # Save as image
            img = Image.fromarray(frame)
            img.save(output_path, 'JPEG', quality=85)

            video.close()
            return output_path

        except Exception as e:
            logger.warning("Could not generate thumbnail", error=str(e))
            return None

    def _hex_to_rgb(self, hex_color: str) -> tuple:
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
