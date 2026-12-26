from html import escape
from wilder_worlds_core import feature_ui as ui
from wilder_worlds_core.patrol_authority import command
from . import activities, time_slots, patrol_planning as rules
from .activity_ui import WeeklyActivities

class PatrolPlanning(WeeklyActivities):

    def __init__(self, screen, owner, game, saved=None, *, advancing=False):
        saved = saved or {}
        self.job_key = saved.get('job')
        self.crew = saved.get('crew')
        self.crew_leader = saved.get('leader')
        self.hunt_period = saved.get('period', 'daytime')
        super().__init__(screen, owner, game, advancing=advancing or saved.get('advancing', False))
        if saved.get('notice'):
            self.notice = saved['notice']
            self.draw()

    def save(self):
        return dict(view='patrol-planning', job=self.job_key, crew=self.crew, leader=self.crew_leader, period=self.hunt_period, notice=self.notice, advancing=self.advancing)

    def draw(self, *, focus=None):
        from wilder_worlds_core.read_queries import scope
        with scope(self.game):
            return self._draw(focus=focus)

    def _draw(self, *, focus=None):
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = ([], {})
        self.change_dropdown = None
        self.text((22, 5, 450, 40), '<b>Patrol duties</b>', heading=True)
        self.button((515, 9, 165, 32), 'Save', ('save',))
        self.value = activities.current(self.game)
        self.target = rules.needs(self.owner, self.game, self.value)
        self.jobs = rules.coverage(self.value, self.owner, self.game, self.target)
        self.version = rules.fingerprint(self.value, self.owner, self.game)
        food = ' Food supply is not enabled.' if self.target['stock'] is None else f" Food: {self.target['stock']:g} available / {self.target['weekly_food']:g} needed this week."
        self.text((22, 49, 660, 74), escape(f"{self.target['population']} Clan cats. ") + escape(food) + '<br>Patrol each border daily at dawn and dusk. In leaf-bare the second watch goes out during the day.', small=True)
        self.widgets.append(ui.panel(self.window, (18, 130, 290, 325)))
        self.crew_card = ui.panel(self.window, (318, 130, 365, 325))
        self.widgets.append(self.crew_card)
        self.list_panel = ui.scroll(self.window, (27, 139, 272, 305), 46 * len(self.jobs) + 5)
        selected = next((job for job in self.jobs if job['key'] == self.job_key), self.jobs[0])
        self.job_key = selected['key']
        for index, job in enumerate(self.jobs):
            row = job['row']
            state = 'Uncovered' if row is None else 'Needs crew' if not job['ready'] else 'Done' if row['status'] == 'completed' else 'Active' if row['status'] == 'active' else 'Planned'
            self.button((5, 5 + index * 46, 235, 36), job['label'] + ' - ' + state, ('job', job['key']), container=self.list_panel, selected=job is selected)
        row = selected['row']
        blocked = rules.editable(row, self.owner, self.game)
        if self.crew is None:
            self.crew = list(row['participants']) if row else []
            self.crew_leader = row['leader'] if row else None
            self.hunt_period = row['period'] if row else 'daytime'
        self.edit_period = selected['period'] if selected['kind'] == 'border' else self.hunt_period
        self.button((12, 10, 160, 32), time_slots.LABELS[self.edit_period], ('period',), container=self.crew_card, enabled=not blocked and selected['kind'] == 'hunting', tooltip='Choose a free period for this hunting patrol. Border patrols keep their assigned shift.')
        available = rules.candidates(self.value, self.owner, self.game, self.edit_period, replacing=row['id'] if row else None)
        names = {cat.ID: str(cat.name) for cat in available}
        self.available_ids = set(names)
        valid_crew = [identifier for identifier in self.crew if identifier in names]
        leader_name = names.get(self.crew_leader, row.get('names', {}).get(self.crew_leader, 'Choose leader') if row else 'Choose leader')
        self.button((179, 10, 173, 32), ui.fitted(leader_name, 160), ('leader',), not blocked and bool(valid_crew), container=self.crew_card, tooltip='Patrol leader. Press to cycle through the selected crew. Skills and experience influence outcomes.')
        self.text((12, 45, 335, 30), f'Selected: {len(self.crew)} / 6 - at least 2', small=True, container=self.crew_card)
        unavailable = [identifier for identifier in self.crew if identifier not in names]
        self.crew_panel = ui.scroll(self.crew_card, (10, 80, 346, 230), 40 * (len(available) + len(unavailable)) + 5)
        for index, identifier in enumerate(unavailable):
            cat = self.owner.all_cats.get(identifier)
            name = str(cat.name) if cat is not None else (row or {}).get('names', {}).get(identifier, 'Unavailable cat')
            departed = row is not None and row['status'] in ('active', 'completed')
            label = name if departed else name + ' - unavailable' + (' (remove)' if not blocked else '')
            tip = 'Recorded member of this patrol.' if departed else blocked or 'Unavailable for this period. Remove this cat and choose a replacement.'
            self.button((4, 4 + index * 40, 305, 32), ui.fitted(label, 285), ('remove_cat', identifier), not blocked, selected=True, container=self.crew_panel, tooltip=tip)
        for index, cat in enumerate(available, start=len(unavailable)):
            skill = rules._skill(cat, selected['kind'])
            self.button((4, 4 + index * 40, 305, 32), ui.fitted(str(cat.name), 285), ('cat', cat.ID), not blocked, selected=cat.ID in self.crew, container=self.crew_panel, tooltip=f'{cat.status.rank}; relevant skill {skill:g}; experience {cat.experience:g}.')
        explanation = blocked or 'Choose fit adults with this period free; unavailable selected cats can be removed. Apprentice groups keep their mentors. Suggested crews use no more than two duties per cat. Catches are not guaranteed.'
        if not selected['ready'] and row is not None:
            explanation = selected['problem'] + ' ' + explanation
        if row is not None:
            issuer = self.owner.all_cats.get(row['decided_by'])
            explanation = 'Assigned by ' + (str(issuer.name) if issuer else row['decided_by']) + '. ' + explanation
        self.details = self.text((22, 463, 660, 67), escape(explanation), small=True)
        self.button((22, 540, 205, 34), 'Suggest crews', ('suggest',), bool(command(self.owner, self.game)), tooltip='Fill uncovered duties and repair available unstarted orders. Keep their time and destination; protect leader orders, lessons and completed outings.')
        ready = not blocked and 2 <= len(self.crew) <= 6 and (len(valid_crew) == len(self.crew)) and (self.crew_leader in valid_crew)
        self.button((243, 540, 215, 34), 'Assign selected crew', ('assign',), ready, tooltip='Remove unavailable cats and choose a leader from the available selected crew.' if not ready else None)
        self.button((475, 540, 205, 34), 'Review coverage', ('confirm',), bool(command(self.owner, self.game)))
        self.text((22, 579, 660, 32), escape(self.notice), small=True)
        self.button((22, 609, 165, 30), 'Activities', ('back',))
        self.button((475, 609, 205, 30), 'Continue week' if self.advancing else 'Close', ('advance' if self.advancing else 'close',), not self.advancing or not rules.needs_review(self.owner, self.game))
        if focus is not None:
            ui.focus(self.actions, focus, fallback=('job', self.job_key))

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get
        if not self.current() or not command(self.owner, self.game):
            self.close()
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get('keybinds'):
            self.dismiss(event)
            return True

        def reveal(widget):
            kind = self.actions[widget][0]
            if kind in ('job', 'cat', 'remove_cat'):
                ui.reveal(self.list_panel if kind == 'job' else self.crew_panel, widget)
        action = ui.keyboard(event, self.actions, reveal=reveal)
        element = getattr(event, 'ui_element', None)
        if action is None:
            if event.type != pygame_gui.UI_BUTTON_START_PRESS or element not in self.actions or (not element.is_enabled):
                return True
            action = self.actions[element]
        try:
            if action[0] == 'close':
                self.close()
                return True
            if action[0] == 'back':
                self.close(focus=False)
                self.screen._ww_activity_window = WeeklyActivities(self.screen, self.owner, self.game, advancing=self.advancing)
                return True
            if action[0] == 'job':
                self.job_key = action[1]
                self.crew = None
                self.notice = ''
            elif action[0] in ('cat', 'remove_cat'):
                if action[1] in self.crew:
                    self.crew.remove(action[1])
                elif action[0] == 'cat' and action[1] in self.available_ids and (len(self.crew) < 6):
                    self.crew.append(action[1])
                if self.crew_leader not in self.crew or self.crew_leader not in self.available_ids:
                    self.crew_leader = next((i for i in self.crew if i in self.available_ids), None)
            elif action[0] == 'period':
                self.hunt_period = time_slots.PERIODS[(time_slots.PERIODS.index(self.hunt_period) + 1) % 4]
                self.crew, self.crew_leader = ([], None)
            elif action[0] == 'leader' and self.crew:
                choices = [i for i in self.crew if i in self.available_ids]
                if choices:
                    self.crew_leader = choices[(choices.index(self.crew_leader) + 1) % len(choices)] if self.crew_leader in choices else choices[0]
            elif action[0] == 'assign':
                rules.assign(self.owner, self.game, self.job_key, self.crew, self.crew_leader, self.version, period=self.edit_period)
                self.notice = 'Crew and time saved. The group will leave in its assigned period.'
                self.crew = None
            elif action[0] == 'suggest':
                rules.fill(self.owner, self.game, self.version)
                self.crew = None
                self.notice = 'Available crews assigned. Review any uncovered duties before continuing.'
            elif action[0] == 'confirm':
                self.notice = rules.confirm(self.owner, self.game, self.version)
            elif action[0] == 'save':
                self.screen.save_button.save_game(self.screen)
                from scripts.game_structure.game.switches import Switch, switch_get_value
                self.notice = 'Saved.' if switch_get_value(Switch.saved_clan) else 'The save did not complete. Check the save message.'
            elif action[0] == 'advance':
                if rules.needs_review(self.owner, self.game):
                    raise activities.ActivityError('Review patrol coverage before advancing.')
                self.close(focus=False)
                self.screen._begin_time_advance()
                return True
            if action[0] not in ('job', 'cat', 'remove_cat', 'period', 'leader', 'save'):
                self.screen.save_button.reset_save()
        except (ValueError, RuntimeError) as error:
            self.notice = str(error)
        self.draw(focus=action)
        return True

def open_window(screen, owner, game, *, advancing=False, saved=None):
    previous = getattr(screen, '_ww_activity_window', None)
    if previous is not None:
        previous.close(focus=False)
    screen._ww_activity_window = PatrolPlanning(screen, owner, game, saved=saved, advancing=advancing)
    return screen._ww_activity_window
from expansions.beneath_silverpelt.availability import install_planning_reads as _ww_silverpelt_planning_reads
_ww_silverpelt_planning_reads(PatrolPlanning)
