from tests.conftest import QUERY


def test_websocket_streams_sources_tokens_and_done(client, pool):
    with client.websocket_connect("/ask/ws/test-session") as ws:
        ws.send_json({"type": "chat_message", "message": QUERY, "use_rag": True})
        first = ws.receive_json()
        assert first["type"] == "sources"
        assert len(first["context_ids"]) == 5
        tokens = 0
        while True:
            frame = ws.receive_json()
            if frame["type"] == "done":
                break
            assert frame["type"] == "token"
            tokens += 1
        assert tokens > 2
        assert frame["citations"] == [1, 2, 3, 4, 5]
        assert frame["run_id"] == first["run_id"]


def test_websocket_rejects_bad_frame_and_stays_open(client, pool):
    with client.websocket_connect("/ask/ws/s") as ws:
        ws.send_json({"type": "chat_message"})
        assert ws.receive_json()["type"] == "error"
        ws.send_json({"type": "chat_message", "message": QUERY, "use_rag": False})
        assert ws.receive_json()["type"] == "sources"
