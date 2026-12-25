"""API tests. Claude is always replaced by a fake: nothing here uses the network or a key.

Run from haaangry-backend:  python -m unittest discover -s tests
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("FEED_JSON", str(BACKEND / "data" / "videos.json"))

# ClaudeClient loads a local .env when imported; tests must not pick up a key.
with mock.patch("dotenv.load_dotenv"):
    from app import data_loader, main
    from app.fallbacks import rank_restaurants
    from app.src import ClaudeClient as claude

main.startup()
from fastapi import HTTPException
from app import schemas

VIDEO = "pgbrAtWxPKc"
ORDER = {
    "id": "o1", "user_id": "u1", "restaurant_id": "r1", "status": "created",
    "items": [{"menu_item_id": "m1", "name_snapshot": "Ramen", "price_cents_snapshot": 1399, "quantity": 2}],
    "subtotal_cents": 2798, "delivery_fee_cents": 199, "total_cents": 2997, "eta_minutes": 0,
}


class FakeClaude:
    """Stands in for ClaudeClient and answers with fixed text."""

    def __init__(self, answer):
        self.answer = answer

    def __call__(self, json_schema=None):
        return self

    def ask_enforce_json(self, prompt):
        return self.answer

    def ask_web_enforce_json(self, prompt):
        return self.answer(prompt) if callable(self.answer) else self.answer


def no_key(*args, **kwargs):
    raise ValueError("no key")


class OrderTests(unittest.TestCase):
    def test_order_is_confirmed(self):
        out = main.create_order(schemas.Order(**ORDER))
        self.assertEqual((out.status, out.eta_minutes, out.total_cents), ("confirmed", 30, 2997))

    def test_free_delivery_is_accepted(self):
        out = main.create_order(schemas.Order(**{**ORDER, "delivery_fee_cents": 0, "total_cents": 2798}))
        self.assertEqual(out.status, "confirmed")

    def test_wrong_totals_and_empty_orders_are_refused(self):
        bad_item = {**ORDER["items"][0], "quantity": -1}
        for change in ({"total_cents": 1}, {"subtotal_cents": 1}, {"items": [], "subtotal_cents": 0, "total_cents": 199},
                       {"items": [bad_item], "subtotal_cents": -1399, "total_cents": -1200}):
            with self.subTest(change), self.assertRaises(HTTPException) as e:
                main.create_order(schemas.Order(**{**ORDER, **change}))
            self.assertEqual(e.exception.status_code, 422)

    def test_options_follow_the_text(self):
        self.assertEqual(main.order_options("x", "Birria tacos").intent, "Birria Tacos")
        self.assertEqual(main.order_options_compat("?video_id=x&title=sushi").intent, "Sushi")
        self.assertEqual(main.llm_text(schemas.LLMTextReq(user_text="spicy ramen"))["intent"], "Spicy Ramen")


class RecommendTests(unittest.TestCase):
    def recommend(self, client):
        with mock.patch.object(main, "ClaudeClient", client):
            return main.recommend_api(schemas.RecommendIn(video_id=VIDEO)).recommendations

    def check_three_by_three(self, blocks):
        self.assertEqual(len({b.restaurant_id for b in blocks}), 3)
        for b in blocks:
            self.assertEqual(len({i.name for i in b.items}), 3)
            self.assertTrue(b.menu_url.startswith("http"))

    def test_claude_picks_are_used(self):
        picks = [{"id": r["id"], "items": [m["name"] for m in r["menu"][3:6]]}
                 for r in main._REST_CATALOG["restaurants"][5:8]]
        blocks = self.recommend(FakeClaude(json.dumps([{"restaurants": picks}])))
        self.assertEqual([b.restaurant_id for b in blocks], [p["id"] for p in picks])
        self.assertEqual([i.name for i in blocks[0].items], picks[0]["items"])
        self.check_three_by_three(blocks)

    def test_bad_picks_are_replaced(self):
        first = main._REST_CATALOG["restaurants"][0]["id"]
        for answer in ('[{"restaurants":[{"id":"made-up"},{"id":"%s","items":["made-up"]},{"id":"%s"}]}]' % (first, first),
                       "[{}]", "not json", '[{"restaurants":"none"}]', '[{"restaurants":[{"id":["x"],"items":3}]}]'):
            with self.subTest(answer):
                self.check_three_by_three(self.recommend(FakeClaude(answer)))

    def test_works_without_a_key(self):
        self.check_three_by_three(self.recommend(no_key))

    def test_keyword_ranking_prefers_matching_dishes(self):
        catalog = {"restaurants": [
            {"id": "a", "name": "Grill", "menu": [{"name": "Steak"}]},
            {"id": "b", "name": "Truck", "menu": [{"name": "Rice"}, {"name": "Birria Taco", "tags": ["taco"]}]},
        ]}
        self.assertEqual(rank_restaurants("Best tacos", "", catalog)[0], ("b", ["Birria Taco", "Rice"]))


class RecipeTests(unittest.TestCase):
    def recipes(self, client, **kwargs):
        with mock.patch.object(main, "ClaudeClient", client):
            return main.recipes(VIDEO, **kwargs)

    def test_articles_then_videos(self):
        def answer(prompt):
            kind = "v" if "youtube" in prompt else "a"
            return json.dumps([{"title": f"{kind}{i}", "link": f"https://x.test/{kind}{i}"} for i in range(4)])
        links = self.recipes(FakeClaude(answer), title="Ramen").links
        self.assertEqual([l.title for l in links],
                         ["Read: a0", "Read: a1", "Read: a2", "Watch: v0", "Watch: v1", "Watch: v2"])

    def test_search_links_without_a_key(self):
        out = self.recipes(no_key, title="Beef & broccoli")
        self.assertEqual(len(out.links), 2)
        self.assertIn("Beef+%26+broccoli", out.links[0].url)
        self.assertTrue(all("Search" in l.title for l in out.links))

    def test_route_answers_without_a_redirect(self):
        self.assertIn("/recipes", [getattr(r, "path", "") for r in main.app.routes])


class FeedTests(unittest.TestCase):
    def test_only_downloaded_videos_are_listed(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.mp4").touch()
            items = [{"id": "a", "download_path": "/elsewhere/a.mp4"}, {"id": "b", "download_path": "/elsewhere/b.mp4"}]
            feed = data_loader.build_feed(items, "http://h/", "/videos", Path(d))
        self.assertEqual([v.url for v in feed], ["http://h/videos/a.mp4"])


class ClaudeClientTests(unittest.TestCase):
    def ask(self, method, text, **kwargs):
        sent = {}

        def create(**request):
            sent.update(request)
            return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)])
        with mock.patch.object(claude.anthropic, "Anthropic",
                               lambda **k: SimpleNamespace(messages=SimpleNamespace(create=create))):
            client = claude.ClaudeClient(api_key="test", **kwargs)
            return getattr(client, method)("question"), sent

    def test_json_is_cut_from_prose(self):
        out, _ = self.ask("ask_web_enforce_json", 'Here:\n[{"title":"A"},\n {"title":"B"}] Enjoy')
        self.assertEqual(json.loads(out), [{"title": "A"}, {"title": "B"}])
        out, _ = self.ask("ask_enforce_json", "nothing")
        self.assertEqual(json.loads(out), [{}])

    def test_schema_text_reaches_the_model(self):
        _, sent = self.ask("ask_enforce_json", "{}", json_schema='{"needs":"restaurants"}')
        self.assertIn('{"needs":"restaurants"}', sent["system"])


if __name__ == "__main__":
    unittest.main()
