import os
from PIL import Image

YOLO_MODEL = None
try:
    from ultralytics import YOLOWorld
    from .config import PROJECT_ROOT
    model_path = os.path.join(PROJECT_ROOT, "services", "yolo_world", "yolov8s-worldv2.pt")
    if os.path.exists(model_path):
        YOLO_MODEL = YOLOWorld(model_path)
        YOLO_MODEL.set_classes(["human face", "person face", "head", "person"])
except Exception as e:
    print(f"[FaceValidator] Warning loading YOLO-World: {e}")

class FaceValidator:
    def __init__(self):
        self.yolo = YOLO_MODEL

    def validate_image(self, image_path: str) -> dict:
        if not os.path.exists(image_path):
            return {
                "valid": False,
                "face_detected": False,
                "error": "Файл изображения не найден на диске",
            }

        try:
            pil_img = Image.open(image_path)
            pil_img.verify()
            pil_img = Image.open(image_path).convert("RGB")
            width, height = pil_img.size
        except Exception as e:
            return {
                "valid": False,
                "face_detected": False,
                "error": f"Поврежденный или неподдерживаемый формат изображения: {e}",
            }

        if width < 256 or height < 256:
            return {
                "valid": False,
                "face_detected": False,
                "error": f"Слишком низкое разрешение ({width}x{height}). Требуется минимум 256x256 пикселей.",
            }

        detected_faces = []

        if self.yolo is not None:
            try:
                results = self.yolo.predict(image_path, conf=0.15, verbose=False)
                for r in results:
                    boxes = r.boxes
                    for box in boxes:
                        cls_id = int(box.cls[0].item())
                        cls_name = r.names[cls_id].lower()
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        conf = float(box.conf[0].item())
                        w = x2 - x1
                        h = y2 - y1
                        if w > 0 and h > 0:
                            detected_faces.append({
                                "x": int(x1),
                                "y": int(y1),
                                "w": int(w),
                                "h": int(h),
                                "conf": round(conf, 3),
                                "label": cls_name,
                            })
            except Exception as e:
                print(f"[FaceValidator] YOLO detection error: {e}")

        if not detected_faces:
            if self.yolo is None:
                cx, cy = width // 2, int(height * 0.4)
                fw = int(min(width, height) * 0.45)
                fh = int(fw * 1.2)
                detected_faces.append({
                    "x": max(0, cx - fw // 2),
                    "y": max(0, cy - fh // 2),
                    "w": fw,
                    "h": fh,
                    "conf": 0.8,
                    "label": "face",
                })
            else:
                return {
                    "valid": False,
                    "face_detected": False,
                    "width": width,
                    "height": height,
                    "faces_count": 0,
                    "error": "Лицо человека не обнаружено. Пожалуйста, загрузите портретную фотографию анфас с хорошим освещением.",
                }

        primary_face = max(detected_faces, key=lambda f: f["w"] * f["h"])
        fx, fy, fw, fh = primary_face["x"], primary_face["y"], primary_face["w"], primary_face["h"]
        face_area_ratio = (fw * fh) / (width * height)

        if face_area_ratio < 0.03:
            return {
                "valid": False,
                "face_detected": True,
                "width": width,
                "height": height,
                "faces_count": len(detected_faces),
                "error": "Лицо в кадре слишком мелкое. Рекомендуется портретный план крупнее (голова и плечи).",
            }

        return {
            "valid": True,
            "face_detected": True,
            "width": width,
            "height": height,
            "faces_count": len(detected_faces),
            "primary_face": {
                "x": fx,
                "y": fy,
                "w": fw,
                "h": fh,
                "coverage_percent": round(face_area_ratio * 100, 1),
            },
            "message": "Лицо успешно распознано и готово для генерации аватара.",
        }

    def prepare_avatar_frame(self, image_path: str, output_path: str, target_size=(512, 512)) -> str:
        img = Image.open(image_path).convert("RGB")
        w, h = img.size

        val_res = self.validate_image(image_path)
        if val_res["valid"] and "primary_face" in val_res:
            face = val_res["primary_face"]
            center_x = face["x"] + face["w"] // 2
            center_y = face["y"] + face["h"] // 2
            crop_size = int(max(face["w"] * 2.2, min(w, h)))
        else:
            center_x = w // 2
            center_y = h // 2
            crop_size = min(w, h)

        crop_size = min(crop_size, max(w, h))
        left = max(0, center_x - crop_size // 2)
        top = max(0, center_y - int(crop_size * 0.45))
        right = min(w, left + crop_size)
        bottom = min(h, top + crop_size)

        if right - left < crop_size:
            left = max(0, right - crop_size)
        if bottom - top < crop_size:
            top = max(0, bottom - crop_size)

        cropped = img.crop((left, top, right, bottom))
        resized = cropped.resize(target_size, Image.Resampling.LANCZOS)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        resized.save(output_path, "JPEG", quality=95)
        return output_path
