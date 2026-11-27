"""Основная игровая сцена: связывает ввод, сектор, интерфейс и переходы."""
from __future__ import annotations

import pygame

from uprising import audio, config
from uprising.game import campaign as campaign_mod
from uprising.game import levels, progression
from uprising.game.level import LevelRuntime
from uprising.game.score import Score
from uprising.graphics import effects, hud
from uprising.graphics.camera import Camera
from uprising.scenes.base import Scene


class GameplayScene(Scene):
    def enter(self, campaign=None, restore=False, resume=False, **kwargs):
        self.campaign = campaign
        self.preset = campaign_mod.preset(campaign)
        if not resume:
            campaign_mod.enter_level(campaign, restore=restore)
        campaign_mod.save(campaign)

        self.score = Score(campaign, self.preset["score_mult"])
        self.runtime = LevelRuntime(campaign, self.score, on_complete=self._on_level_complete)
        self.camera = Camera(self.runtime.sector.pixel_size)
        self.camera.snap(self.runtime.player.pos)

        self.overlay = None
        self.autosave = config.AUTOSAVE_INTERVAL
        self.equip_timer = 0.0
        self.equip_info = None
        self.completing = False

        audio.play_music(self.campaign["level"])
        level = levels.get(campaign["level"])
        self.runtime.toast(f"{level['name']} — {level['subtitle']}", config.ACCENT, 3.6)

    def exit(self):
        audio.stop_music()

    def obscured(self):
        campaign_mod.save(self.campaign)

    # ------------------------------------------------------------------
    # переходы
    # ------------------------------------------------------------------
    def _on_level_complete(self):
        if self.completing:
            return
        self.completing = True

        from uprising.scenes.story import StoryScene
        level = levels.get(self.campaign["level"])
        finished = campaign_mod.advance_level(self.campaign)
        campaign_mod.save(self.campaign)

        if finished:
            from uprising.scenes.results import VictoryScene

            def to_victory():
                self.app.scenes.push(VictoryScene(), campaign=self.campaign)

            self.app.scenes.push(StoryScene(), lines=level["outro"], on_finish=to_victory,
                                  heading="Финал")
            return

        def start_next():
            next_level = levels.get(self.campaign["level"])
            campaign_mod.enter_level(self.campaign)
            campaign_mod.save(self.campaign)

            def launch():
                self.app.scenes.pop()      # текущий сектор
                self.app.scenes.push(GameplayScene(), campaign=self.campaign, resume=True)

            if next_level["intro"]:
                self.app.scenes.push(StoryScene(), lines=next_level["intro"], on_finish=launch,
                                      heading=next_level["name"])
            else:
                launch()

        self.app.scenes.push(StoryScene(), lines=level["outro"], on_finish=start_next,
                              heading=level["name"])

    def _handle_death(self):
        if campaign_mod.lose_life(self.campaign):
            self.runtime.respawn_player()
            audio.play("life_lost", 0.6)
            campaign_mod.save(self.campaign)
        else:
            from uprising.scenes.results import SectorLostScene
            campaign_mod.save(self.campaign)
            self.app.scenes.push(SectorLostScene(), campaign=self.campaign)

    # ------------------------------------------------------------------
    # ввод
    # ------------------------------------------------------------------
    def handle_event(self, event):
        if self.overlay:
            self.overlay.handle_event(event)
            return
        if event.type == pygame.KEYDOWN:
            scancode = getattr(event, "scancode", None)
            if scancode == pygame.KSCAN_ESCAPE:
                from uprising.scenes.pause import PauseScene
                self.app.scenes.push(PauseScene())
            elif scancode == pygame.KSCAN_TAB:
                from uprising.scenes.mapscreen import MapScene
                self.app.scenes.push(MapScene(), runtime=self.runtime)
            elif scancode == pygame.KSCAN_E:
                self.runtime.interact()

    def _pick_upgrade(self, card):
        progression.apply_card(card, self.runtime.player.hero)
        self.runtime.player.pending_upgrades = max(0, self.runtime.player.pending_upgrades - 1)
        self.overlay = None
        campaign_mod.save(self.campaign)

    # ------------------------------------------------------------------
    # цикл
    # ------------------------------------------------------------------
    def update(self, dt):
        player = self.runtime.player

        if player.pending_upgrades > 0 and self.overlay is None:
            self.overlay = hud.UpgradeOverlay(progression.draw_cards(), self._pick_upgrade)
        if self.overlay:
            return

        state = self.app.input
        mouse_world = self.camera.to_world(pygame.mouse.get_pos())
        controls = {
            "move": state.move_vector(),
            "aim": mouse_world,
            "shooting": pygame.mouse.get_pressed()[0],
            "dash": state.held("dash"),
        }

        self.runtime.update(dt, controls)

        shake = self.runtime.take_shake()
        if shake:
            self.camera.add_shake(shake)
        self.camera.update(dt)
        self.camera.follow(player.pos)

        if player.last_equip:
            self.equip_info = player.last_equip
            self.equip_timer = 3.2
            player.last_equip = None
        self.equip_timer = max(0.0, self.equip_timer - dt)

        if not player.alive:
            self._handle_death()
            return

        self.autosave -= dt
        if self.autosave <= 0:
            self.autosave = config.AUTOSAVE_INTERVAL
            campaign_mod.save(self.campaign)

    # ------------------------------------------------------------------
    # отрисовка
    # ------------------------------------------------------------------
    def draw(self, surface):
        surface.fill(config.BG)
        self.runtime.draw(surface, self.camera)

        if self.runtime.alarm.active:
            effects.alarm_vignette(surface)

        player = self.runtime.player
        hud.draw_player_panel(surface, player)
        hud.draw_run_panel(surface, self.campaign, self.score, self.runtime.alarm)
        hud.draw_wave_banner(surface, self.runtime.wave_label)

        boss = self.runtime.active_boss
        if boss:
            hud.draw_boss_bar(surface, boss)

        if self.equip_timer > 0 and self.equip_info:
            hud.draw_gear_compare(surface, self.equip_info, self.equip_timer)
        hud.draw_toasts(surface, self.runtime.toasts)

        effects.low_hp_vignette(surface, player.hp / player.max_hp if player.max_hp else 0)
        effects.damage_vignette(surface, player.damage_flash / 0.4)

        if self.overlay:
            self.overlay.draw(surface)
