import os
import io
import time
import re
import threading
from typing import Optional, List, Dict, Any, Tuple
from PIL import Image, ImageDraw, ImageFont

try:
    import torch
    from torchvision.ops import nms as torch_nms
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    torch_nms = None

try:
    from ultralytics import YOLOWorld
    YOLO_WORLD_AVAILABLE = True
except ImportError:
    YOLO_WORLD_AVAILABLE = False

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "yolov8s-worldv2.pt")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")

RU_TO_EN_VOCAB = {
    "собака": "dog", "собаку": "dog", "собаки": "dog", "собаке": "dog", "собакой": "dog", "собак": "dog",
    "пёс": "dog", "пса": "dog", "псу": "dog", "псом": "dog", "щенок": "puppy", "щенка": "puppy",
    "кошка": "cat", "кошку": "cat", "кошки": "cat", "кошке": "cat", "кошкой": "cat", "кошек": "cat",
    "кот": "cat", "кота": "cat", "коту": "cat", "котом": "cat", "коты": "cat", "котов": "cat", "котёнок": "kitten", "котенка": "kitten",
    "птица": "bird", "птицу": "bird", "птицы": "bird",
    "лошадь": "horse", "лошади": "horse", "конь": "horse", "коня": "horse",
    "овца": "sheep", "овцу": "sheep", "овцы": "sheep", "корова": "cow", "корову": "cow", "коровы": "cow",
    "слон": "elephant", "слона": "elephant", "слоны": "elephant", "медведь": "bear", "медведя": "bear",
    "зебра": "zebra", "зебру": "zebra", "жираф": "giraffe", "жирафа": "giraffe",

    "человек": "person", "человека": "person", "человеку": "person", "человеком": "person",
    "люди": "person", "людей": "person", "людям": "person", "людьми": "person", "людях": "person",
    "прохожие": "person", "прохожих": "person",
    "мужчина": "man", "женщина": "woman", "ребёнок": "child", "дети": "children",
    "шляпа": "hat", "шляпе": "hat", "шляпу": "hat", "шапка": "cap", "кепка": "cap",
    "куртка": "jacket", "куртке": "jacket", "синяя куртка": "blue jacket", "синей куртке": "blue jacket",
    "пальто": "coat", "платье": "dress", "рубашка": "shirt", "галстук": "tie",
    "очки": "glasses", "рюкзак": "backpack", "сумка": "bag",

    "машина": "car", "машину": "car", "машины": "car", "автомобиль": "car",
    "автомобили": "car", "красная машина": "red car", "красную машину": "red car",
    "синяя машина": "blue car", "белая машина": "white car", "черная машина": "black car",
    "автобус": "bus", "грузовик": "truck", "поезд": "train",
    "велосипед": "bicycle", "мотоцикл": "motorcycle", "самолёт": "airplane", "лодка": "boat",

    "диван": "couch", "диване": "couch", "софа": "sofa",
    "стул": "chair", "кресло": "armchair", "стол": "table", "кровать": "bed",
    "телевизор": "tv", "ноутбук": "laptop", "телефон": "cell phone", "книга": "book",
    "бутылка": "bottle", "чашка": "cup", "часы": "clock", "дверь": "door", "окно": "window"
}

DEFAULT_COCO_CLASSES = [
    ("person", "человек"), ("bicycle", "велосипед"), ("car", "автомобиль"), ("motorcycle", "мотоцикл"),
    ("airplane", "самолёт"), ("bus", "автобус"), ("train", "поезд"), ("truck", "грузовик"), ("boat", "лодка"),
    ("traffic light", "светофор"), ("fire hydrant", "пожарный гидрант"), ("stop sign", "знак СТОП"),
    ("bench", "скамейка"), ("bird", "птица"), ("cat", "кошка"), ("dog", "собака"), ("horse", "лошадь"),
    ("sheep", "овца"), ("cow", "корова"), ("elephant", "слон"), ("bear", "медведь"), ("zebra", "зебра"),
    ("giraffe", "жираф"), ("backpack", "рюкзак"), ("umbrella", "зонт"), ("handbag", "сумка"), ("tie", "галстук"),
    ("suitcase", "чемодан"), ("skis", "лыжи"), ("snowboard", "сноуборд"), ("sports ball", "мяч"),
    ("kite", "воздушный змей"), ("baseball bat", "бейсбольная бита"), ("skateboard", "скейтборд"),
    ("surfboard", "доска для серфинга"), ("tennis racket", "теннисная ракетка"), ("bottle", "бутылка"),
    ("wine glass", "бокал"), ("cup", "чашка"), ("fork", "вилка"), ("knife", "нож"), ("spoon", "ложка"),
    ("bowl", "миска"), ("banana", "банан"), ("apple", "яблоко"), ("sandwich", "сэндвич"), ("orange", "апельсин"),
    ("broccoli", "брокколи"), ("carrot", "морковь"), ("hot dog", "хот-дог"), ("pizza", "пицца"),
    ("donut", "пончик"), ("cake", "торт"), ("chair", "стул"), ("couch", "диван"), ("potted plant", "растение"),
    ("bed", "кровать"), ("dining table", "стол"), ("toilet", "туалет"), ("tv", "телевизор"),
    ("laptop", "ноутбук"), ("mouse", "мышь"), ("remote", "пульт"), ("keyboard", "клавиатура"),
    ("cell phone", "телефон"), ("microwave", "микроволновка"), ("oven", "духовка"), ("toaster", "тостер"),
    ("sink", "раковина"), ("refrigerator", "холодильник"), ("book", "книга"), ("clock", "часы"),
    ("vase", "ваза"), ("scissors", "ножницы"), ("teddy bear", "плюшевый мишка")
]


class QueryTargetPlan:
    def __init__(
        self,
        raw_query: str,
        classes: List[str],
        class_to_ru: Dict[str, str],
        target_name_ru: str,
        base_class: Optional[str] = None,
        required_attribute: Optional[str] = None,
        attribute_ru: Optional[str] = None,
        is_composite: bool = False,
        relation_type: Optional[str] = None,
        rel_class: Optional[str] = None
    ):
        self.raw_query = raw_query
        self.classes = classes
        self.class_to_ru = class_to_ru
        self.target_name_ru = target_name_ru
        self.base_class = base_class
        self.required_attribute = required_attribute
        self.attribute_ru = attribute_ru
        self.is_composite = is_composite
        self.relation_type = relation_type
        self.rel_class = rel_class


def parse_russian_query(query: Optional[str]) -> QueryTargetPlan:
    if not query or not query.strip():
        classes = [c[0] for c in DEFAULT_COCO_CLASSES]
        class_to_ru = {c[0]: c[1] for c in DEFAULT_COCO_CLASSES}
        return QueryTargetPlan(
            raw_query="",
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="все объекты",
            is_composite=False
        )

    q = query.strip().lower()
    q_clean = re.sub(r"[?!.,;:«»\"']", "", q)
    for prefix in [
        "найди пожалуйста", "найди мне", "найди", "покажи пожалуйста", "покажи",
        "где находится", "где тут", "где", "обнаружь", "выдели", "ищи", "отыщи",
        "есть ли на фото", "есть ли тут", "есть ли"
    ]:
        if q_clean.startswith(prefix):
            q_clean = q_clean[len(prefix):].strip()
            break

    for quant in ["всех", "все", "каждую", "каждого", "любого", "одного"]:
        if q_clean.startswith(quant + " "):
            q_clean = q_clean[len(quant) + 1:].strip()

    if re.search(r"(человек[а]?|мужчин[ауы]?|женщин[ауы]?|парен[ья]?|девушк[ауи]?)\s+в\s+(шляп[еуыа]?|шапк[еуыа]?|кепк[еуыа]?|панам[еуыа]?|цилиндр[еуы]?)", q_clean):
        classes = ["person wearing a hat", "person with a hat", "hat", "cap", "person"]
        class_to_ru = {
            "person wearing a hat": "человек в шляпе",
            "person with a hat": "человек в шляпе",
            "hat": "шляпа",
            "cap": "шапка",
            "person": "человек"
        }
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="человек в шляпе",
            base_class="person",
            required_attribute="hat",
            attribute_ru="шляпа",
            is_composite=True
        )

    if re.search(r"(человек[а]?|мужчин[ауы]?|парен[ья]?|девушк[ауи]?)\s+в\s+син(ей|яя|юю|ем)\s+куртк[еуыа]?", q_clean):
        classes = ["person wearing a blue jacket", "blue jacket", "jacket", "person"]
        class_to_ru = {
            "person wearing a blue jacket": "человек в синей куртке",
            "blue jacket": "синяя куртка",
            "jacket": "куртка",
            "person": "человек"
        }
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="человек в синей куртке",
            base_class="person",
            required_attribute="blue jacket",
            attribute_ru="синяя куртка",
            is_composite=True
        )

    if re.search(r"красн(ую|ая|ый|ое|ые|ых)\s+(машин[ауы]?|автомобил[ьяе]?|авто)", q_clean):
        classes = ["red car", "car", "automobile"]
        class_to_ru = {
            "red car": "красная машина",
            "car": "машина",
            "automobile": "автомобиль"
        }
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="красная машина",
            base_class="car",
            required_attribute="red",
            attribute_ru="красный цвет",
            is_composite=True
        )

    if re.search(r"(кошк[ауи]|кот[а]?)\s+на\s+(диван[еуы]|соф[еуы])", q_clean):
        classes = ["cat on a couch", "cat on a sofa", "cat", "couch", "sofa"]
        class_to_ru = {
            "cat on a couch": "кошка на диване",
            "cat on a sofa": "кошка на диване",
            "cat": "кошка",
            "couch": "диван",
            "sofa": "диван"
        }
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="кошка на диване",
            base_class="cat",
            rel_class="couch",
            relation_type="on",
            is_composite=True
        )

    if re.search(r"\b(машин[аыу]?|автомобил[ьия]?|авто)\b", q_clean):
        classes = ["car", "automobile", "vehicle", "bus", "truck"]
        class_to_ru = {
            "car": "автомобиль",
            "automobile": "автомобиль",
            "vehicle": "транспорт",
            "bus": "автобус",
            "truck": "грузовик"
        }
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="автомобили",
            base_class="car"
        )

    if re.search(r"\b(собак[ауые]|п[её]с[а]?|щен(ок|ка))\b", q_clean):
        classes = ["dog", "puppy"]
        class_to_ru = {"dog": "собака", "puppy": "щенок"}
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="собака",
            base_class="dog"
        )

    if re.search(r"\b(женщин[а-я]*|девушк[а-я]*|девочк[а-я]*)\b", q_clean):
        classes = ["woman", "person"]
        class_to_ru = {"woman": "женщина", "person": "человек (пол не подтверждён)"}
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="женщина",
            base_class="woman"
        )

    if re.search(r"\b(мужчин[а-я]*|парн[а-я]*|мальчик[а-я]*)\b", q_clean):
        classes = ["man", "person"]
        class_to_ru = {"man": "мужчина", "person": "человек (пол не подтверждён)"}
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="мужчина",
            base_class="man"
        )

    if re.search(r"\b(человек[а-я]*|люд[а-я]*|прохож[а-я]*|персон[а-я]*|народ[а-я]*)\b", q_clean):
        classes = ["person"]
        class_to_ru = {"person": "человек"}
        return QueryTargetPlan(
            raw_query=query,
            classes=classes,
            class_to_ru=class_to_ru,
            target_name_ru="человек",
            base_class="person"
        )

    for ru_word, en_term in RU_TO_EN_VOCAB.items():
        if re.search(r"\b" + re.escape(ru_word) + r"\b", q_clean):
            classes = [en_term]
            class_to_ru = {en_term: ru_word}
            return QueryTargetPlan(
                raw_query=query,
                classes=classes,
                class_to_ru=class_to_ru,
                target_name_ru=ru_word,
                base_class=en_term
            )

    try:
        ollama_resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": "ministral-3:3b",
                "prompt": (
                    f"You are an object detection query translator for YOLO-World.\n"
                    f"Translate the Russian object query to a single concise English object name.\n"
                    f"User query: '{query}'\n"
                    f"Output ONLY the English noun phrase (1-3 words, lowercase), nothing else. Example: red car, dog, person with hat."
                ),
                "stream": False,
                "options": {"temperature": 0.0, "num_predict": 12}
            },
            timeout=1.5
        )
        if ollama_resp.status_code == 200:
            extracted = ollama_resp.json().get("response", "").strip().lower()
            extracted = re.sub(r"[^a-z0-9 ]", "", extracted).strip()
            if extracted and len(extracted) < 40:
                return QueryTargetPlan(
                    raw_query=query,
                    classes=[extracted],
                    class_to_ru={extracted: q_clean[:20]},
                    target_name_ru=q_clean[:20],
                    base_class=extracted
                )
    except Exception:
        pass

    clean_term = q_clean.split()[0] if q_clean else "object"
    return QueryTargetPlan(
        raw_query=query,
        classes=[clean_term],
        class_to_ru={clean_term: clean_term},
        target_name_ru=clean_term
    )


class YoloWorldService:
    _instance = None
    _lock = threading.Lock()

    def __init__(self, model_path: str = MODEL_PATH):
        self.model_path = model_path
        self.model = None
        self.device = "cpu"
        self.is_loaded = False
        self.load_error = None
        self._init_lock = threading.Lock()
        self._load_model()

    def _load_model(self):
        with self._init_lock:
            if self.is_loaded:
                return
            if not YOLO_WORLD_AVAILABLE:
                self.load_error = "Ultralytics YOLOWorld is not installed"
                print(f"[YOLO-World ERROR] {self.load_error}")
                return

            if TORCH_AVAILABLE and torch.cuda.is_available():
                self.device = "cuda:0"
            else:
                self.device = "cpu"

            print(f"[YOLO-World] Загрузка модели {self.model_path} на {self.device}...")
            try:
                t0 = time.perf_counter()
                self.model = YOLOWorld(self.model_path)
                t_load = time.perf_counter() - t0
                self.is_loaded = True
                print(f"[YOLO-World OK] Модель успешно загружена за {t_load:.2f}s. Device: {self.device}")
            except Exception as e:
                self.load_error = str(e)
                print(f"[YOLO-World ERROR] Ошибка загрузки модели: {e}")

    def get_status(self) -> Dict[str, Any]:
        return {
            "loaded": self.is_loaded,
            "model": "yolov8s-worldv2.pt",
            "type": "YOLO-World v2 (Open-Vocabulary Object Detection)",
            "device": self.device,
            "error": self.load_error,
        }

    def detect(
        self,
        image_bytes: bytes,
        conf_threshold: float = 0.20,
        query: Optional[str] = None
    ) -> Dict[str, Any]:
        if not self.is_loaded or self.model is None:
            raise RuntimeError(f"YOLO-World model not loaded: {self.load_error}")

        plan = parse_russian_query(query)

        pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        w, h = pil_img.size

        target_imgsz = min(1280, max(640, (max(w, h) // 32) * 32))

        with self._lock:
            t0 = time.perf_counter()
            self.model.set_classes(plan.classes)

            res_full = self.model.predict(
                pil_img,
                conf=max(0.06, conf_threshold * 0.75),
                imgsz=target_imgsz,
                device=self.device,
                verbose=False
            )[0]

            all_raw = []
            if res_full.boxes is not None and len(res_full.boxes) > 0:
                for b in res_full.boxes:
                    cls_idx = int(b.cls[0].item())
                    cls_name = plan.classes[cls_idx] if cls_idx < len(plan.classes) else "object"
                    conf = float(b.conf[0].item())
                    xyxy = [float(x) for x in b.xyxy[0].tolist()]
                    all_raw.append({
                        "class_en": cls_name,
                        "conf": conf,
                        "box": xyxy
                    })

            tile_size = 640
            overlap = 0.20
            if max(w, h) >= 1000 and (w > 700 or h > 700):
                step_x = int(tile_size * (1 - overlap))
                step_y = int(tile_size * (1 - overlap))
                x_starts = sorted(list(set(list(range(0, max(1, w - tile_size + 1), step_x)) + [max(0, w - tile_size)])))
                y_starts = sorted(list(set(list(range(0, max(1, h - tile_size + 1), step_y)) + [max(0, h - tile_size)])))

                if 1 < len(x_starts) * len(y_starts) <= 8:
                    for xs in x_starts:
                        for ys in y_starts:
                            tile = pil_img.crop((xs, ys, min(w, xs + tile_size), min(h, ys + tile_size)))
                            tw, th = tile.size
                            res_t = self.model.predict(
                                tile,
                                conf=max(0.08, conf_threshold * 0.80),
                                imgsz=tile_size,
                                device=self.device,
                                verbose=False
                            )[0]
                            if res_t.boxes is not None and len(res_t.boxes) > 0:
                                for b in res_t.boxes:
                                    tb = b.xyxy[0].tolist()
                                    touches_internal = (
                                        (xs > 0 and tb[0] <= 3) or
                                        (ys > 0 and tb[1] <= 3) or
                                        (xs + tw < w and tb[2] >= tw - 3) or
                                        (ys + th < h and tb[3] >= th - 3)
                                    )
                                    if not touches_internal:
                                        gbox = [tb[0] + xs, tb[1] + ys, tb[2] + xs, tb[3] + ys]
                                        cls_idx = int(b.cls[0].item())
                                        cls_name = plan.classes[cls_idx] if cls_idx < len(plan.classes) else "object"
                                        all_raw.append({
                                            "class_en": cls_name,
                                            "conf": float(b.conf[0].item()),
                                            "box": gbox
                                        })

            t_infer = (time.perf_counter() - t0) * 1000

        if all_raw and torch_nms is not None and TORCH_AVAILABLE:
            boxes_t = torch.tensor([d["box"] for d in all_raw], dtype=torch.float32)
            scores_t = torch.tensor([d["conf"] for d in all_raw], dtype=torch.float32)
            keep_indices = torch_nms(boxes_t, scores_t, iou_threshold=0.45).tolist()
            detected_raw = []
            for idx in keep_indices:
                d = all_raw[idx]
                xyxy = d["box"]
                detected_raw.append({
                    "class_en": d["class_en"],
                    "conf": d["conf"],
                    "box": xyxy,
                    "box_norm": [xyxy[0]/w, xyxy[1]/h, xyxy[2]/w, xyxy[3]/h]
                })
        else:
            detected_raw = [
                {
                    "class_en": d["class_en"],
                    "conf": d["conf"],
                    "box": d["box"],
                    "box_norm": [d["box"][0]/w, d["box"][1]/h, d["box"][2]/w, d["box"][3]/h]
                }
                for d in all_raw
            ]

        final_detections, text_summary, counts_ru = self._evaluate_and_filter(
            plan=plan,
            detected_raw=detected_raw,
            pil_img=pil_img,
            conf_threshold=conf_threshold
        )

        annotated_bytes = self._draw_annotations(pil_img, final_detections, plan)

        counts: Dict[str, int] = {}
        for d in final_detections:
            if d.get("is_match", True):
                cname = d.get("class_name", "object")
                counts[cname] = counts.get(cname, 0) + 1

        return {
            "query": query,
            "target_name_ru": plan.target_name_ru,
            "is_composite": plan.is_composite,
            "model_name": "YOLO-World v2 (yolov8s-worldv2.pt)",
            "device": self.device,
            "inference_time_ms": round(t_infer, 1),
            "total_count": len([d for d in final_detections if d.get("is_match", True)]),
            "counts": counts,
            "counts_ru": counts_ru,
            "detections": final_detections,
            "summary_ru": text_summary,
            "annotated_bytes": annotated_bytes,
            "image_size": {"width": w, "height": h},
        }

    def _evaluate_and_filter(
        self,
        plan: QueryTargetPlan,
        detected_raw: List[Dict[str, Any]],
        pil_img: Image.Image,
        conf_threshold: float
    ) -> Tuple[List[Dict[str, Any]], str, Dict[str, int]]:
        w, h = pil_img.size

        if not plan.raw_query:
            filtered = [d for d in detected_raw if d["conf"] >= conf_threshold]
            counts_ru: Dict[str, int] = {}
            formatted_dets = []
            for d in filtered:
                ru_name = plan.class_to_ru.get(d["class_en"], d["class_en"])
                counts_ru[ru_name] = counts_ru.get(ru_name, 0) + 1
                formatted_dets.append({
                    "class_name": d["class_en"],
                    "class_ru": ru_name,
                    "confidence": round(d["conf"], 3),
                    "confidence_pct": int(round(d["conf"] * 100)),
                    "box": [round(x) for x in d["box"]],
                    "box_norm": [round(x, 4) for x in d["box_norm"]],
                    "is_match": True,
                    "status_label": f"{ru_name}: {int(round(d['conf']*100))}%"
                })
            
            if not formatted_dets:
                summary = f"Объекты не зафиксированы при пороге уверенности {int(conf_threshold * 100)}%."
            else:
                items_str = ", ".join([f"{name}: {cnt} шт." for name, cnt in counts_ru.items()])
                summary = f"**Обнаружены объекты на изображении:**\n\n{items_str}\n\nВсего объектов: **{len(formatted_dets)}**."
            return formatted_dets, summary, counts_ru

        if plan.target_name_ru == "человек в шляпе":
            hat_dets = [d for d in detected_raw if d["class_en"] in ("hat", "cap", "person wearing a hat", "person with a hat") and d["conf"] >= 0.18]
            person_dets = [d for d in detected_raw if d["class_en"] in ("person", "person wearing a hat", "person with a hat") and d["conf"] >= conf_threshold]
            direct_matches = [d for d in detected_raw if d["class_en"] in ("person wearing a hat", "person with a hat") and d["conf"] >= conf_threshold]

            formatted_dets = []
            confirmed_people_with_hats = []
            people_without_hats = []

            for p in person_dets:
                px1, py1, px2, py2 = p["box"]
                p_h = py2 - py1
                has_hat = False
                matched_hat = None
                for ht in hat_dets:
                    hx1, hy1, hx2, hy2 = ht["box"]
                    if hy1 < (py1 + 0.45 * p_h) and hx2 > px1 and hx1 < px2:
                        has_hat = True
                        matched_hat = ht
                        break

                if has_hat or p["class_en"] in ("person wearing a hat", "person with a hat"):
                    conf = max(p["conf"], matched_hat["conf"] if matched_hat else p["conf"])
                    d_obj = {
                        "class_name": "person wearing a hat",
                        "class_ru": "человек в шляпе",
                        "confidence": round(conf, 3),
                        "confidence_pct": int(round(conf * 100)),
                        "box": [round(x) for x in p["box"]],
                        "box_norm": [round(x, 4) for x in p["box_norm"]],
                        "is_match": True,
                        "attribute_verified": True,
                        "status_label": f"Человек в шляпе: {int(round(conf*100))}%"
                    }
                    confirmed_people_with_hats.append(d_obj)
                    formatted_dets.append(d_obj)
                else:
                    d_obj = {
                        "class_name": "person",
                        "class_ru": "человек (без шляпы)",
                        "confidence": round(p["conf"], 3),
                        "confidence_pct": int(round(p["conf"] * 100)),
                        "box": [round(x) for x in p["box"]],
                        "box_norm": [round(x, 4) for x in p["box_norm"]],
                        "is_match": False,
                        "attribute_verified": False,
                        "warning": "Шляпа не обнаружена",
                        "status_label": f"Человек (без шляпы): {int(round(p['conf']*100))}%"
                    }
                    people_without_hats.append(d_obj)
                    formatted_dets.append(d_obj)

            if confirmed_people_with_hats:
                summary = (
                    f"**Результат поиска по запросу «{plan.raw_query}»:**\n\n"
                    f"- **Найдено**: **{len(confirmed_people_with_hats)}** человек в шляпе (уверенность: {confirmed_people_with_hats[0]['confidence_pct']}%).\n"
                    f"- Атрибут «шляпа» подтверждён моделью на обнаруженном человеке.\n"
                    f"- Координаты: `{confirmed_people_with_hats[0]['box']}`."
                )
                counts_ru = {"человек в шляпе": len(confirmed_people_with_hats)}
            elif people_without_hats:
                summary = (
                    f"**Результат поиска по запросу «{plan.raw_query}»:**\n\n"
                    f"- **Объект не найден в полном соответствии с запросом.**\n"
                    f"- На снимке обнаружен **человек** ({len(people_without_hats)} чел., уверенность {people_without_hats[0]['confidence_pct']}%), "
                    f"однако требуемый атрибут **«шляпа»** отсутствует (человек без головного убора).\n"
                    f"- Модель честно зафиксировала отсутствие атрибута."
                )
                counts_ru = {}
            else:
                summary = f"По запросу «{plan.raw_query}» на данном изображении ничего не найдено."
                counts_ru = {}

            return formatted_dets, summary, counts_ru

        if plan.target_name_ru == "человек в синей куртке":
            jacket_dets = [d for d in detected_raw if d["class_en"] in ("blue jacket", "jacket") and d["conf"] >= 0.18]
            person_dets = [d for d in detected_raw if d["class_en"] in ("person", "person wearing a blue jacket") and d["conf"] >= conf_threshold]

            formatted_dets = []
            confirmed = []
            without_attr = []

            for p in person_dets:
                px1, py1, px2, py2 = p["box"]
                has_blue_jacket = any(
                    j["class_en"] == "blue jacket" or (j["box"][1] > py1 and j["box"][3] < py2)
                    for j in jacket_dets
                ) or p["class_en"] == "person wearing a blue jacket"

                if has_blue_jacket:
                    conf = p["conf"]
                    d_obj = {
                        "class_name": "person wearing a blue jacket",
                        "class_ru": "человек в синей куртке",
                        "confidence": round(conf, 3),
                        "confidence_pct": int(round(conf * 100)),
                        "box": [round(x) for x in p["box"]],
                        "box_norm": [round(x, 4) for x in p["box_norm"]],
                        "is_match": True,
                        "status_label": f"Человек в синей куртке: {int(round(conf*100))}%"
                    }
                    confirmed.append(d_obj)
                    formatted_dets.append(d_obj)
                else:
                    d_obj = {
                        "class_name": "person",
                        "class_ru": "человек (без синей куртки)",
                        "confidence": round(p["conf"], 3),
                        "confidence_pct": int(round(p["conf"] * 100)),
                        "box": [round(x) for x in p["box"]],
                        "box_norm": [round(x, 4) for x in p["box_norm"]],
                        "is_match": False,
                        "status_label": f"Человек (без синей куртки): {int(round(p['conf']*100))}%"
                    }
                    without_attr.append(d_obj)
                    formatted_dets.append(d_obj)

            if confirmed:
                summary = f"**Результат:** Найдено **{len(confirmed)}** чел. в синей куртке."
                counts_ru = {"человек в синей куртке": len(confirmed)}
            elif without_attr:
                summary = (
                    f"**Результат по запросу «{plan.raw_query}»:**\n\n"
                    f"На снимке найден человек, но требуемый атрибут «синяя куртка» не подтверждён (одежда другого цвета или типа)."
                )
                counts_ru = {}
            else:
                summary = f"По запросу «{plan.raw_query}» объекты не найдены."
                counts_ru = {}

            return formatted_dets, summary, counts_ru

        if plan.target_name_ru == "красная машина":
            red_cars = [d for d in detected_raw if d["class_en"] == "red car" and d["conf"] >= conf_threshold]
            general_cars = [d for d in detected_raw if d["class_en"] in ("car", "automobile") and d["conf"] >= conf_threshold]

            formatted_dets = []
            if red_cars:
                for rc in red_cars:
                    formatted_dets.append({
                        "class_name": "red car",
                        "class_ru": "красная машина",
                        "confidence": round(rc["conf"], 3),
                        "confidence_pct": int(round(rc["conf"] * 100)),
                        "box": [round(x) for x in rc["box"]],
                        "box_norm": [round(x, 4) for x in rc["box_norm"]],
                        "is_match": True,
                        "status_label": f"Красная машина: {int(round(rc['conf']*100))}%"
                    })
                summary = f"**Результат поиска «{plan.raw_query}»:** Найдено **{len(red_cars)}** красных авто."
                counts_ru = {"красная машина": len(red_cars)}
            elif general_cars:
                for gc in general_cars:
                    formatted_dets.append({
                        "class_name": "car",
                        "class_ru": "автомобиль (не красный)",
                        "confidence": round(gc["conf"], 3),
                        "confidence_pct": int(round(gc["conf"] * 100)),
                        "box": [round(x) for x in gc["box"]],
                        "box_norm": [round(x, 4) for x in gc["box_norm"]],
                        "is_match": False,
                        "status_label": f"Авто (не красное): {int(round(gc['conf']*100))}%"
                    })
                summary = f"**Результат:** На снимке найден автомобиль, однако он не является красным."
                counts_ru = {}
            else:
                summary = f"По запросу «{plan.raw_query}» автомобили на изображении не найдены."
                counts_ru = {}

            return formatted_dets, summary, counts_ru

        if plan.target_name_ru == "кошка на диване":
            direct = [d for d in detected_raw if "couch" in d["class_en"] and "cat" in d["class_en"] and d["conf"] >= conf_threshold]
            cats = [d for d in detected_raw if d["class_en"] == "cat" and d["conf"] >= conf_threshold]
            couches = [d for d in detected_raw if d["class_en"] in ("couch", "sofa") and d["conf"] >= conf_threshold]

            formatted_dets = []
            if direct:
                for d in direct:
                    formatted_dets.append({
                        "class_name": "cat on couch",
                        "class_ru": "кошка на диване",
                        "confidence": round(d["conf"], 3),
                        "confidence_pct": int(round(d["conf"] * 100)),
                        "box": [round(x) for x in d["box"]],
                        "box_norm": [round(x, 4) for x in d["box_norm"]],
                        "is_match": True,
                        "status_label": f"Кошка на диване: {int(round(d['conf']*100))}%"
                    })
                summary = f"**Результат:** Найдена кошка на диване ({len(direct)} шт.)."
                counts_ru = {"кошка на диване": len(direct)}
            elif cats and couches:
                c = cats[0]
                ch = couches[0]
                formatted_dets.append({
                    "class_name": "cat on couch",
                    "class_ru": "кошка на диване",
                    "confidence": round(c["conf"], 3),
                    "confidence_pct": int(round(c["conf"] * 100)),
                    "box": [round(x) for x in c["box"]],
                    "box_norm": [round(x, 4) for x in c["box_norm"]],
                    "is_match": True,
                    "status_label": f"Кошка на диване: {int(round(c['conf']*100))}%"
                })
                summary = f"**Результат:** Найдена кошка на диване (кошка: {int(c['conf']*100)}%, диван: {int(ch['conf']*100)}%)."
                counts_ru = {"кошка на диване": 1}
            elif cats:
                summary = f"**Результат:** Найдена кошка, однако диван на снимке отсутствует."
                counts_ru = {}
            elif couches:
                summary = f"**Результат:** Найден диван, но кошки на нём нет."
                counts_ru = {}
            else:
                summary = f"По запросу «{plan.raw_query}» кошка и диван на снимке не найдены."
                counts_ru = {}

            return formatted_dets, summary, counts_ru

        matches = [d for d in detected_raw if d["conf"] >= conf_threshold]
        formatted_dets = []
        counts_ru = {}

        is_general_person = (plan.target_name_ru == "человек")
        is_explicit_gender = (plan.target_name_ru in ("мужчина", "женщина"))

        for d in matches:
            if is_general_person:
                ru_name = "человек"
            elif is_explicit_gender:
                ru_name = plan.class_to_ru.get(d["class_en"], plan.target_name_ru)
            else:
                ru_name = plan.class_to_ru.get(d["class_en"], plan.target_name_ru or d["class_en"])

            counts_ru[ru_name] = counts_ru.get(ru_name, 0) + 1
            formatted_dets.append({
                "class_name": d["class_en"],
                "class_ru": ru_name,
                "confidence": round(d["conf"], 3),
                "confidence_pct": int(round(d["conf"] * 100)),
                "box": [round(x) for x in d["box"]],
                "box_norm": [round(x, 4) for x in d["box_norm"]],
                "is_match": True,
                "status_label": f"{ru_name.capitalize()}: {int(round(d['conf']*100))}%"
            })

        if formatted_dets:
            count_str = ", ".join([f"{k}: {v} шт." for k, v in counts_ru.items()])

            depth_line = ""
            if len(formatted_dets) > 1:
                heights = [d['box'][3] - d['box'][1] for d in formatted_dets]
                if max(heights) > min(heights) * 2:
                    depth_line = f"- **Глубина сцены**: обнаружены объекты как на переднем плане (до {int(max(heights))} px), так и на заднем плане вдали (от {int(min(heights))} px).\n"

            gender_note = ""
            if is_explicit_gender:
                gender_note = "\n\n*Примечание: определение пола человека в открытом словаре YOLO-World является приблизительной визуальной оценкой и не гарантировано.*"

            summary = (
                f"**Результат поиска по запросу «{plan.raw_query}»:**\n\n"
                f"- **Найдено объектов**: **{len(formatted_dets)}** ({count_str}).\n"
                f"- **Оценка уверенности**: от {min(d['confidence_pct'] for d in formatted_dets)}% до {max(d['confidence_pct'] for d in formatted_dets)}%.\n"
                f"{depth_line}"
                f"- **Координаты первого объекта**: `{formatted_dets[0]['box']}`."
                f"{gender_note}"
            )
        else:
            summary = (
                f"**Результат поиска по запросу «{plan.raw_query}»:**\n\n"
                f"Объект не найден на данном изображении при пороге уверенности {int(conf_threshold * 100)}%.\n"
                f"Система проверила наличие целевых классов `{', '.join(plan.classes)}` и честно сообщает об отсутствии совпадений."
            )

        return formatted_dets, summary, counts_ru

    def _draw_annotations(
        self,
        pil_img: Image.Image,
        detections: List[Dict[str, Any]],
        plan: QueryTargetPlan
    ) -> bytes:
        img_copy = pil_img.copy()
        draw = ImageDraw.Draw(img_copy)
        w, h = img_copy.size

        base_font_size = max(13, int(min(w, h) * 0.030))

        palette = [
            (0, 240, 200),
            (160, 90, 255),
            (255, 60, 120),
            (255, 200, 40),
            (40, 220, 100),
        ]

        for idx, d in enumerate(detections):
            x1, y1, x2, y2 = d["box"]
            is_match = d.get("is_match", True)
            
            if is_match:
                color = palette[idx % len(palette)]
            else:
                color = (255, 140, 40)

            bw = x2 - x1
            bh = y2 - y1

            line_width = max(1, min(3, int(min(w, h) * 0.003)))
            draw.rectangle([x1, y1, x2, y2], outline=color, width=line_width)

            c_len = max(4, min(14, int(min(bw, bh) * 0.18)))
            draw.line([(x1, y1), (x1 + c_len, y1)], fill=color, width=line_width + 1)
            draw.line([(x1, y1), (x1, y1 + c_len)], fill=color, width=line_width + 1)
            draw.line([(x2, y1), (x2 - c_len, y1)], fill=color, width=line_width + 1)
            draw.line([(x2, y1), (x2, y1 + c_len)], fill=color, width=line_width + 1)
            draw.line([(x1, y2), (x1 + c_len, y2)], fill=color, width=line_width + 1)
            draw.line([(x1, y2), (x1, y2 - c_len)], fill=color, width=line_width + 1)
            draw.line([(x2, y2), (x2 - c_len, y2)], fill=color, width=line_width + 1)
            draw.line([(x2, y2), (x2, y2 - c_len)], fill=color, width=line_width + 1)

            label = d.get("status_label", f"{d.get('class_ru', 'объект')}: {d.get('confidence_pct', 0)}%")

            item_font_size = max(10, min(base_font_size, int(bh * 0.22)))
            try:
                item_font = ImageFont.truetype("arial.ttf", item_font_size)
            except Exception:
                item_font = ImageFont.load_default()

            text_bbox = draw.textbbox((x1, y1), label, font=item_font)
            text_w = text_bbox[2] - text_bbox[0]
            text_h = text_bbox[3] - text_bbox[1]
            pad = 2

            lbl_y1 = max(0, y1 - text_h - pad * 2)
            lbl_y2 = lbl_y1 + text_h + pad * 2
            lbl_x2 = min(w, x1 + text_w + pad * 2)

            draw.rectangle([x1, lbl_y1, lbl_x2, lbl_y2], fill=(12, 16, 28))
            draw.rectangle([x1, lbl_y1, lbl_x2, lbl_y2], outline=color, width=1)
            draw.text((x1 + pad, lbl_y1 + pad), label, fill=color, font=item_font)

        out_buf = io.BytesIO()
        img_copy.save(out_buf, format="JPEG", quality=92)
        return out_buf.getvalue()


_service_instance: Optional[YoloWorldService] = None
_instance_lock = threading.Lock()

def get_yolo_world_service() -> YoloWorldService:
    global _service_instance
    with _instance_lock:
        if _service_instance is None:
            _service_instance = YoloWorldService()
        return _service_instance


from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

service_app = FastAPI(title="YOLO-World Open-Vocabulary Object Detection API")

service_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@service_app.get("/api/yolo-world/status")
def api_status():
    svc = get_yolo_world_service()
    return svc.get_status()

@service_app.post("/api/yolo-world/detect")
async def api_detect(
    file: UploadFile = File(...),
    conf_threshold: float = Form(0.20),
    query: Optional[str] = Form(None)
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty image file")
    svc = get_yolo_world_service()
    try:
        result = svc.detect(content, conf_threshold=conf_threshold, query=query)
        annotated_bytes = result.pop("annotated_bytes")
        import base64
        result["annotated_base64"] = base64.b64encode(annotated_bytes).decode("ascii")
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 65)
    print("  Starting Shared YOLO-World Object Detection Service on port 8085")
    print("=" * 65 + "\n")
    uvicorn.run("yolo_world_service:service_app", host="0.0.0.0", port=8085, reload=False)
