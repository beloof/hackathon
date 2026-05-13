import torch
import torchaudio
from imagebind import data
from imagebind.models import imagebind_model
from imagebind.models.imagebind_model import ModalityType
from typing import List


class EmbeddingService:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"[ImageBind] Loading model on {self.device}...")
        self.model = imagebind_model.imagebind_huge(pretrained=True)
        self.model.eval()
        self.model.to(self.device)
        print("[ImageBind] Ready.")

    def embed_text(self, text: str) -> List[float]:
        inputs = {ModalityType.TEXT: data.load_and_transform_text([text], self.device)}
        with torch.no_grad():
            embeddings = self.model(inputs)
        return embeddings[ModalityType.TEXT][0].cpu().numpy().tolist()

    def embed_texts_batch(self, texts: List[str]) -> List[List[float]]:
        inputs = {ModalityType.TEXT: data.load_and_transform_text(texts, self.device)}
        with torch.no_grad():
            embeddings = self.model(inputs)
        return embeddings[ModalityType.TEXT].cpu().numpy().tolist()

    def embed_image(self, image_path: str) -> List[float]:
        inputs = {ModalityType.VISION: data.load_and_transform_vision_data([image_path], self.device)}
        with torch.no_grad():
            embeddings = self.model(inputs)
        return embeddings[ModalityType.VISION][0].cpu().numpy().tolist()

    def embed_audio(self, audio_path: str) -> List[float]:
        import librosa
        import torch.nn.functional as F

        SAMPLE_RATE = 16000
        NUM_MEL_BINS = 128
        TARGET_LENGTH = 204
        CLIP_DURATION = 2
        CLIPS_PER_VIDEO = 3
        MEAN, STD = -4.268, 9.138

        waveform_np, _ = librosa.load(audio_path, sr=SAMPLE_RATE, mono=False)
        if waveform_np.ndim == 1:
            waveform_np = waveform_np[None, :]
        waveform = torch.from_numpy(waveform_np).float()

        total = waveform.shape[1]
        clip_len = int(CLIP_DURATION * SAMPLE_RATE)
        stride = max((total - clip_len) // max(CLIPS_PER_VIDEO - 1, 1), 0)

        clips = []
        for i in range(CLIPS_PER_VIDEO):
            start = min(i * stride, max(total - clip_len, 0))
            clip = waveform[:, start: start + clip_len]
            if clip.shape[1] < clip_len:
                clip = F.pad(clip, (0, clip_len - clip.shape[1]))
            melspec = torchaudio.compliance.kaldi.fbank(
                clip,
                htk_compat=True,
                sample_frequency=SAMPLE_RATE,
                use_energy=False,
                window_type="hanning",
                num_mel_bins=NUM_MEL_BINS,
                dither=0.0,
                frame_shift=10,
            )
            p = TARGET_LENGTH - melspec.shape[0]
            melspec = F.pad(melspec, (0, 0, 0, p)) if p > 0 else melspec[:TARGET_LENGTH]
            melspec = (melspec - MEAN) / STD
            clips.append(melspec.T.unsqueeze(0))  # [1, 128, 204]

        audio_tensor = torch.stack(clips, dim=0).unsqueeze(0).to(self.device)  # [1, 3, 1, 128, 204]
        with torch.no_grad():
            embeddings = self.model({ModalityType.AUDIO: audio_tensor})
        return embeddings[ModalityType.AUDIO][0].cpu().numpy().tolist()


embedding_service = EmbeddingService()
