"""The stand-in app the KaraFun host tests drive."""


class FakeApp:
    def __init__(self):
        self.settings = {"karafun_provider_enabled": True}
        self.entry = None
        self.statuses, self.notes, self.finished, self.faded, self.shown_kt = [], [], [], [], []
        self._active_external_karafun = {"entry": None}
    def _run_on_ui_thread(self, fn): fn()
    def _karafun_entry_artist_title(self, entry): return entry.get("artist", ""), entry.get("title", "")
    def _set_karafun_entry_status(self, entry, status, *, message="", notify=False, level="info"):
        entry["karafun_status"] = status
        self.statuses.append((status, message))
    def _karafun_active_entry(self): return self.entry
    def _karafun_search_queries_for_entry(self, entry): return ["NOFX Linoleum", "Linoleum NOFX", "Linoleum", "NOFX"]
    def _show_processing_notification(self, text, level="info"): self.notes.append((level, text))
    def _schedule_save_data(self, ms): pass
    def update_queue_display(self): pass
    @staticmethod
    def _apply_verified_duration(entry, value, *, source):
        entry["duration"] = value; entry["duration_estimated"] = False; return True
    def _fade_bg_for_external_karafun(self): self.faded.append(1)
    def _karafun_show_key_tempo(self, key, tempo): self.shown_kt.append((key, tempo))
    def _transport_shadow(self): return None
    def _finish_external_karafun_playback(self, action, *, expected_active=None): self.finished.append((action, expected_active))
