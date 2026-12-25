"""FM-044 a FM-046. Comissão nos três ramos do RID 1232."""

import os
from contextlib import nullcontext, redirect_stdout
from dataclasses import replace
from datetime import date
from io import StringIO
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_player import PlayerMatch, CASES
from src.fm2008 import PlayerSnapshot, StaffSnapshot
from src.fm2008.coach import COACH_FIELDS, COACH_PROFILES, SCALED
from src.fm2008.entities import build_index
from src.fm2008.loader import BUILDS, LoadError
from src.fm2008.player_info import GAME_DATES
from src.fm2008.__main__ import main

STAFF, HYBRID, HUMAN = 0x40000, 0x42000, 0x43000


class StaffMatch(PlayerMatch):
    def __init__(self, case=CASES[-1]):
        super().__init__(case)
        self.write(GAME_DATES[BUILDS[case[:2]].name], "hh", 200, 2008)
        for p, start, link, ptr in ((STAFF, -44, -8, 0xC1000), (HUMAN, -660, -624, 0xC2000)):
            self.write(p+start, "5h", 300, 500, 700, 150, -9)
            self.put(p+link, ptr)
            self.write(ptr+28, "40B", *range(1, 41))
            self.write(p+72, "hh", 59, 1980)
            self.write(p+91, "4B", 19, 8, 4, 1)
            self.put(p+160, 0xB3000)
            self.put(p+204, 0xB1000)
        self.put(STAFF+208, 0xB2000)
        self.write(HUMAN-32, "6B", 11, 12, 13, 14, 15, 16)


class StaffTests(TestCase):
    def prepare(self, case=CASES[-1]):
        self.mem = StaffMatch(case)
        self.idx = build_index(self.mem, self.mem.snapshot())

    def read(self, pid):
        return StaffSnapshot.from_id(self.mem, self.idx, pid)

    def test_all_layouts(self):
        for case in CASES:
            self.prepare(case)
            for pid, ptr in ((13, 0xC1000), (14, 0xC0000), (15, 0xC2000)):
                with self.subTest(build=self.mem.private, pid=pid):
                    s = self.read(pid)
                    self.assertEqual(s.career.pointer, ptr)
                    self.assertEqual(s.career.attributes.block, bytes(range(1, 41)))
                    self.assertEqual(s.nations[0].name, "Brasil")
                    self.assertEqual(s.names.full_name, "Ana da Silva")
                    self.assertEqual(s.contract.salary, 777)
                    self.assertEqual(s.clubs[0].id, 77)
                    self.assertEqual(s.personality.raw, bytes(range(1, 9)))
                    if pid == 14:
                        player = PlayerSnapshot.from_id(self.mem, self.idx, pid)
                        self.assertEqual(s.age, player.player.age)
                        self.assertEqual(s.career, player.coach)
                        self.assertEqual(s.names, player.names)
                        self.assertEqual(s.contract, player.player.contract)
                        self.assertEqual(s.relations, player.player.relations)
                    else:
                        self.assertEqual(s.info.birthday, date(1980, 2, 29))
                        self.assertEqual(s.age, 28)
                        self.assertEqual((s.info.caps, s.info.youth_caps, s.info.goals,
                                          s.info.youth_goals), (19, 8, 4, 1))
                        c = s.career
                        self.assertEqual((c.home_rep, c.current_rep, c.world_rep, c.ca, c.pa),
                                         (300, 500, 700, 150, -9))
                    if pid == 15:
                        self.assertEqual(tuple(vars(s.manager).values()), tuple(range(11, 17)))
                        self.assertIsNone(s.relations)
                    else:
                        self.assertIsNone(s.manager)
                        self.assertEqual(len(s.relation_targets), 2)

    def test_hybrid_shared_fields_and_independent_previews(self):
        for case in CASES:
            self.prepare(case)
            before = (self.mem.data.copy(), self.mem.records.copy())
            staff = self.read(14)
            shot = PlayerSnapshot.from_id(self.mem, self.idx, 14)
            player = shot.player
            with self.subTest(build=staff.build):
                self.assertIs(staff.identity, player.identity)
                self.assertEqual(staff.build, player.build)
                self.assertEqual(staff.game_date, player.game_date)
                self.assertEqual(staff.nations, shot.identity.nations)
                self.assertEqual(staff.info.birthday, player.info.birthday)
                for field, value in vars(staff.info).items():
                    self.assertEqual(value, getattr(player.info, field))
                self.assertEqual(staff.personality, player.personality)
                self.assertEqual(staff.clubs, shot.contract_clubs)
                self.assertEqual(staff.relation_targets, shot.relation_targets)
                self.assertEqual(staff.relations.to_bytes(), player.relations.to_bytes())
                donor = self.idx.at("jogador", 0)
                self.assertEqual(staff.preview_names(self.mem, self.idx, common=donor),
                                 shot.preview_names(self.mem, self.idx, common=donor))
                self.assertNotEqual(staff.career.ca, player.info.ca)
                for scale in (20, 100):
                    for key in COACH_FIELDS:
                        change = {key: 90}
                        via_staff = staff.preview(values=change, scale=scale)
                        via_player = shot.preview_coach(change, scale=scale)
                        self.assertEqual(via_staff.career, via_player.coach)
                        self.assertIs(via_player.player, player)
                        self.assertIs(via_player.skills, shot.skills)
                self.assertEqual(staff.preview(profile="legend").career.ca, 200)
                self.assertEqual(self.read(14), staff)
                self.assertEqual(before, (self.mem.data, self.mem.records))

    def test_shared_skills_pointer_bounds(self):
        for case in CASES:
            self.prepare(case)
            addr = HYBRID - (92 if self.mem.private == 44497 else 88)
            for invalid in (1, 0xffff, 2**32-107, 0xffffffff):
                self.mem.put(addr, invalid)
                for cls in (StaffSnapshot, PlayerSnapshot):
                    with self.subTest(build=self.mem.private, ptr=invalid, api=cls.__name__):
                        with self.assertRaisesRegex(LoadError, "habilidades"):
                            cls.from_id(self.mem, self.idx, 14)
            self.mem.put(addr, 0)
            self.assertEqual(self.read(14).career,
                             PlayerSnapshot.from_id(self.mem, self.idx, 14).coach)
            self.mem.put(addr, 2**32-108)
            self.mem.write(2**32-80, "80B", *range(80))
            self.assertEqual(self.read(14).career,
                             PlayerSnapshot.from_id(self.mem, self.idx, 14).coach)

    def test_invalid_ids(self):
        self.prepare()
        for pid in (-1, 2**32, True, "13"):
            with self.assertRaises(LoadError):
                self.read(pid)

    def test_profiles_and_adjustment(self):
        for case in CASES:
            self.prepare(case)
            for pid in (13, 14, 15):
                s = self.read(pid)
                for scale in (20, 100):
                    for name, (level, ca, pa) in COACH_PROFILES.items():
                        p = s.preview(profile=name, scale=scale)
                        self.assertEqual((p.career.ca, p.career.pa), (ca, pa))
                        self.assertEqual(set(p.career.attributes.display(scale).values()), {level})
                        self.assertEqual(p.career.attributes["CoachTechnical"], level*(100//scale))
                        self.assertEqual(p.career.attributes["CoachTechnique"], level)
                        self.assertIs(p.contract, s.contract)
                        self.assertIs(p.manager, s.manager)
                        for step in (-1, 1):
                            q = p.preview(step=step, scale=scale)
                            for key, value in q.career.attributes.display(scale).items():
                                maximum = scale if key in SCALED else 20
                                self.assertEqual(value, max(1, min(maximum, level+step)))
                            self.assertEqual((q.career.ca, q.career.pa), (ca, pa))
                self.assertEqual(s, self.read(pid))

    def test_edit_one_and_personal_data(self):
        self.prepare()
        for pid in (13, 14, 15):
            s = self.read(pid)
            for i, key in enumerate(COACH_FIELDS):
                data = s.preview(values={key: 90}, scale=100).career.attributes.block
                self.assertEqual(data[:i]+data[i+1:], bytes(range(1, i+1))+bytes(range(i+2, 41)))
                self.assertEqual(data[i], 90 if key in SCALED else 20)
            p = s.preview_info(birthday=date(1984, 12, 31), caps=200, world_rep=7000)
            self.assertEqual((p.info.birth_day, p.info.caps, p.career.world_rep), (365, 200, 7000))
            plan = s.preview_names(self.mem, self.idx, first=self.idx.at("jogador", 0))
            self.assertEqual(plan.changed_writes()[0][0], s.identity.ptr+44)
            self.assertEqual(s, self.read(pid))
            self.assertEqual(s.contract.with_amounts("GBP", salary=1200).salary, 1200)
            self.assertEqual(s.contract.salary, 777)

    def test_ui_limits(self):
        self.prepare()
        s = self.read(15)
        changed = s.preview_info(ca=250, pa=-8, home_rep=20000, current_rep=-1)
        self.assertEqual((changed.career.ca, changed.career.pa, changed.career.home_rep,
                          changed.career.current_rep), (200, 1, 10000, 1))
        self.assertEqual(s.career.pa, -9)
        p = s.preview_manager(loyalty=25, hands_on_approach=0)
        self.assertEqual((p.manager.loyalty, p.manager.hands_on_approach), (20, 1))
        self.assertIs(p.personality, s.personality)
        with self.assertRaises(LoadError):
            self.read(14).preview_manager(loyalty=1)

    def test_optional(self):
        self.prepare()
        for off in (-8, 160, 204, 208):
            self.mem.put(STAFF+off, 0)
        s = self.read(13)
        self.assertEqual((s.career.attributes, s.contract, s.personality, s.relations),
                         (None, None, None, ()))
        with self.assertRaises(LoadError):
            s.preview(profile="legend")

    def test_invalid_inputs(self):
        self.prepare()
        s = self.read(15)
        for changes in (dict(step=0), dict(profile="x"), dict(profile="legend", step=1)):
            with self.assertRaises(ValueError):
                s.preview(**changes)
        for changes in (dict(caps=-1), dict(pa=True), dict(pointer=1)):
            with self.assertRaises(ValueError):
                s.preview_info(**changes)
        with self.assertRaises(LoadError):
            self.read(11)
        with self.assertRaises(LoadError):
            StaffSnapshot.read(self.mem, self.idx, replace(s.identity))
        self.mem.put(STAFF+20, 15)
        self.idx = build_index(self.mem, self.mem.snapshot())
        with self.assertRaises(LoadError):
            self.read(15)

    def test_stale_or_invalid(self):
        for address, value in ((STAFF, 0), (STAFF+80, 0), (STAFF+20, 2),
                               (STAFF-8, 1), (STAFF-8, STAFF-44), (STAFF-8, 0xB1000),
                               (0x33004, HUMAN)):
            self.prepare()
            self.mem.put(address, value)
            with self.assertRaises(LoadError):
                self.read(13)

    def test_late_mutations(self):
        for address in (HUMAN-660, HUMAN-32, HUMAN+72, HUMAN+91, 0xC2000+28, 0xB5000+16):
            self.prepare()
            original = self.mem.read
            def mutate(addr, size):
                data = original(addr, size)
                if addr == address:
                    self.mem.data[addr] ^= 1
                return data
            with patch.object(self.mem, "read", side_effect=mutate), self.assertRaises(LoadError):
                self.read(15)

    def test_cli(self):
        self.prepare()
        output = StringIO()
        with patch("src.fm2008.__main__.game",
                   return_value=nullcontext((self.mem, self.mem.version, self.mem.private))), redirect_stdout(output):
            main(["--staff", "15", "--perfil", "world-class", "--atributo-tecnico",
                  "CoachFitness", "19", "--nome", "apelido", "11"])
        for text in ("CA 160 | PA 190", "CoachFitness=19", "financial_control=11", "Jota"):
            self.assertIn(text, output.getvalue())


@skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
class StaffEvidence(TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.cil import CILReader
        cls.cil = CILReader.from_file(os.environ["FMRTE_EXE"])

    def test_bound_validators(self):
        ops = self.cil.method(184).instructions
        handlers = {}
        for i, op in enumerate(ops):
            if op.opcode != "ldftn" or op.token not in (0x06000000+189, 0x06000000+210):
                continue
            control = ops[i-2]
            if control.opcode == "ldfld":
                key = control.operand.split("::txtStaff")[-1]
                handlers[key] = op.token & 0xffffff
        self.assertEqual(handlers, {k: 189 if k in SCALED else 210 for k in COACH_FIELDS})

    def test_person_layouts(self):
        fields = {
            "CoachID": 20, "CoachFirstNamePTR": 44, "CoachLastNamePTR": 48,
            "CoachCommonNamePTR": 52, "CoachDiaNasc": 72, "CoachAnoNasc": 74,
            "CoachNationPTR": 80, "CoachIntCaps": 91, "CoachSubCaps": 92,
            "CoachIntGoals": 93, "CoachSubGoals": 94, "CoachContractPTR": 160,
            "CoachPersonalityPTR": 204, "CoachRelationsPTR": 208,
            "CoachAttributesPTR": -8, "GamerAttributesPTR": -624,
            "GamerFinancialControl": -32, "GamerSquadDiscipline": -31,
            "GamerLoaylty": -30, "GamerTacticalConsitency": -29,
            "GamerDomesticPlayerBias": -28, "GamerHandsOnAproach": -27,
        }
        for prefix, base in (("Coach", -44), ("Gamer", -660)):
            for i, suffix in enumerate(("HomeRep", "CurRep", "WorldRep", "CA", "PA")):
                fields[prefix+suffix] = base + i*2
        for rid, case in zip((1173, 1172, 1171, 1170), CASES):
            ops = self.cil.method(rid).instructions
            offsets = {op.operand.split("::Offset")[-1]: ops[i-1].operand
                       for i, op in enumerate(ops) if op.opcode == "stsfld"}
            self.assertEqual(tuple(offsets[k] for k in ("Staff", "PlayerStaff", "Gamer")),
                             BUILDS[case[:2]].staff_types)
            for key, value in fields.items():
                self.assertEqual(offsets[key], value, (rid, key))

    def test_profiles(self):
        for rid, expected in zip((195, 197, 198, 199, 200, 201, 202), COACH_PROFILES.values()):
            ops = self.cil.method(rid).instructions
            levels = tuple(op.operand if op.operand is not None else int(op.opcode[-1])
                           for op in ops if op.opcode.startswith("ldc.i4"))
            self.assertEqual(levels, expected)
            self.assertEqual([op.token for op in ops if op.opcode == "call"],
                             [0x06000000+193, 0x06000000+196])
        for rid, opcode in ((203, "ldc.i4.1"), (204, "ldc.i4.0")):
            ops = self.cil.method(rid).instructions
            self.assertEqual(ops[2].opcode, opcode)
            self.assertEqual(ops[3].token, 0x06000000+194)

    def test_load_save_and_bindings(self):
        for caller, targets in ((196, (1213, 1215)), (206, (1233,)), (264, (1219, 1217, 1233)),
                                (1232, (1178, 1179, 1180, 1181, 356, 1314, 1319)),
                                (1233, (1316, 673))):
            tokens = [op.token for op in self.cil.method(caller).instructions]
            for target in targets:
                self.assertIn(0x06000000+target, tokens)
        for rid, branches in ((1232, (0x9a, 0x27, 0x136)), (1233, (0x143, 0x2c4, 0x1bc))):
            ops = self.cil.method(rid).instructions
            self.assertEqual(next(op.operand for op in ops if op.opcode == "switch"), branches)
        for rid in (1232, 1233):
            ops = self.cil.method(rid).instructions
            keys = [op.operand.split("::Offset")[-1] for op in ops if op.opcode == "ldsfld"]
            self.assertTrue({"GamerLoaylty", "GamerTacticalConsitency", "GamerFinancialControl",
                             "GamerDomesticPlayerBias", "GamerHandsOnAproach",
                             "GamerSquadDiscipline"}.issubset(keys))
