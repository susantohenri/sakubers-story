import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_gallery


class BuildGalleryTest(unittest.TestCase):
    def test_unrepresented_candidates_are_added_to_random_seasons(self):
        videos = [
            {
                "id": video_id,
                "title": f"Video {video_id}",
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "duration_seconds": 10,
            }
            for video_id in "abcdef"
        ]
        categories = [
            {"id": "comedy", "title": "Comedy"},
            {"id": "small", "title": "Small"},
        ]
        classified = {
            "a": ["comedy"],
            "b": ["comedy"],
            "c": ["comedy"],
            "d": ["small"],
            "f": ["removed-category"],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            candidates_path = temp_path / "candidates.json"
            categories_path = temp_path / "categories.json"
            classified_path = temp_path / "classified.json"
            output_path = temp_path / "data.json"
            candidates_path.write_text(json.dumps({"videos": videos}), encoding="utf-8")
            categories_path.write_text(json.dumps(categories), encoding="utf-8")
            classified_path.write_text(json.dumps(classified), encoding="utf-8")

            fake_api_client = types.SimpleNamespace(
                load_config=lambda: {
                    "min_videos_per_gallery": 2,
                    "max_videos_per_gallery": 2,
                }
            )
            with (
                patch.object(build_gallery, "CANDIDATES_PATH", str(candidates_path)),
                patch.object(build_gallery, "CATEGORIES_PATH", str(categories_path)),
                patch.object(build_gallery, "CLASSIFIED_PATH", str(classified_path)),
                patch.object(build_gallery, "DATA_JSON_PATH", str(output_path)),
                patch.dict(sys.modules, {"api_client": fake_api_client}),
            ):
                self.assertEqual(build_gallery.run_build(), 0)

            result = json.loads(output_path.read_text(encoding="utf-8"))

        galleries = result["galleries"]
        random_galleries = [g for g in galleries if g["title"].startswith("Random - Season ")]
        self.assertEqual([g["title"] for g in random_galleries], [
            "Random - Season 1",
            "Random - Season 2",
        ])
        self.assertEqual(
            [video["id"] for gallery in random_galleries for video in gallery["videos"]],
            ["c", "d", "e", "f"],
        )
        represented_ids = {
            video["id"] for gallery in galleries for video in gallery["videos"]
        }
        self.assertEqual(represented_ids, {video["id"] for video in videos})
        self.assertEqual([len(gallery["videos"]) for gallery in random_galleries], [2, 2])

    def test_more_than_50_categories_are_not_truncated_and_random_ids_unique(self):
        videos = [
            {
                "id": f"v{i:03d}",
                "title": f"Video {i}",
                "url": f"https://www.youtube.com/watch?v=v{i:03d}",
                "duration_seconds": 10,
            }
            for i in range(60)
        ]
        categories = [
            {"id": f"cat-{i:03d}", "title": f"Category {i}"}
            for i in range(55)
        ]
        # One category id collides with the default Random gallery id.
        categories[0]["id"] = "random-season-1"
        classified = {f"v{i:03d}": [categories[i]["id"]] for i in range(55)}

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            candidates_path = temp_path / "candidates.json"
            categories_path = temp_path / "categories.json"
            classified_path = temp_path / "classified.json"
            output_path = temp_path / "data.json"
            candidates_path.write_text(json.dumps({"videos": videos}), encoding="utf-8")
            categories_path.write_text(json.dumps(categories), encoding="utf-8")
            classified_path.write_text(json.dumps(classified), encoding="utf-8")

            fake_api_client = types.SimpleNamespace(
                load_config=lambda: {
                    "min_videos_per_gallery": 1,
                    "max_videos_per_gallery": 3,
                }
            )
            with (
                patch.object(build_gallery, "CANDIDATES_PATH", str(candidates_path)),
                patch.object(build_gallery, "CATEGORIES_PATH", str(categories_path)),
                patch.object(build_gallery, "CLASSIFIED_PATH", str(classified_path)),
                patch.object(build_gallery, "DATA_JSON_PATH", str(output_path)),
                patch.dict(sys.modules, {"api_client": fake_api_client}),
            ):
                self.assertEqual(build_gallery.run_build(), 0)

            result = json.loads(output_path.read_text(encoding="utf-8"))

        galleries = result["galleries"]
        # All 55 categories are kept, plus Random seasons for the 5 uncategorized videos.
        category_galleries = [
            g for g in galleries if not g["title"].startswith("Random - Season ")
        ]
        self.assertEqual(len(category_galleries), 55)

        random_galleries = [g for g in galleries if g["title"].startswith("Random - Season ")]
        self.assertEqual(
            [g["title"] for g in random_galleries],
            ["Random - Season 1", "Random - Season 2"],
        )
        self.assertEqual(
            [video["id"] for gallery in random_galleries for video in gallery["videos"]],
            ["v055", "v056", "v057", "v058", "v059"],
        )
        self.assertEqual([len(g["videos"]) for g in random_galleries], [3, 2])

        gallery_ids = [g["id"] for g in galleries]
        self.assertEqual(len(gallery_ids), len(set(gallery_ids)))

        represented_ids = {
            video["id"] for gallery in galleries for video in gallery["videos"]
        }
        self.assertEqual(represented_ids, {video["id"] for video in videos})


if __name__ == "__main__":
    unittest.main()