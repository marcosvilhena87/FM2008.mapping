"""Movimentos preferidos do FMRTE 2008, RIDs 11–30 e 715–716."""

from dataclasses import dataclass
from types import MappingProxyType

# Chaves e grafia do XML português da revisão cac57ca.
LABELS = MappingProxyType({
    "4000": "Corre com a bola pela esquerda",
    "4001": "Corre com a bola pela direita",
    "4002": "Corre com a bola pelo centro",
    "4003": "Entra na grande área adversária",
    "4004": "Troca de flancos",
    "4005": "Chega á frente sempre que possível",
    "4006": "Joga curto e simples",
    "4007": "Tenta desmarcações muitas vezes",
    "4008": "Remata de longe",
    "4009": "Remata com força",
    "4010": "Remata em jeito",
    "4011": "Remata com efeito",
    "4012": "Gosta de rodear o Guarda Redes",
    "4013": "Gosta de jogar no limite do fora-de-jogo",
    "4014": "Usa a parte de fora do pé",
    "4015": "Marca adversários em cima",
    "4016": "Provoca adversários",
    "4017": "Discute com os áribitros",
    "4018": "Joga de costas para a baliza",
    "4019": "Vem perto buscar o jogo",
    "4020": "Procura fazer tabelas",
    "4021": "Gosta de fazer balão sobre o guarda redes",
    "4022": "Gere o ritmo de jogo",
    "4023": "Tenta pontapés de bicicleta",
    "4024": "Procura o passe em vez de tentar o golo",
    "4025": "Não faz passes a rasgar",
    "4026": "Pára o jogo",
    "4027": "Desarma adversários",
    "4028": "Mete a bola no pé direito antes de ir para a finta",
    "4029": "Mete a bola no pé esquerdo antes de ir para a finta",
    "4030": "Adora ter a bola",
    "4031": "Chega tarde á área adversária",
    "4032": "Tenta jogar fora da confusão",
    "4033": "Fica sempre atrás",
    "4034": "Evita usar o pé menos forte",
    "4035": "Tenta truques",
    "4036": "Tenta pontapés de livre",
    "4037": "Cai ao mínimo toque",
    "4038": "Não cai ao mínimo toque",
    "4039": "Vem para dentro",
    "4040": "Vai á linha",
    "4041": "Puxa pelos adeptos",
    "4042": "Tenta chutar de primeira",
    "4043": "Tenta fazer passes longos",
    "4044": "Gosta de ter bola no pé",
    "4045": "Marca livres com força",
    "4046": "Usa e abusa da finta",
    "4047": "Gosta de passar para mudar de flanco",
})
VISIBLE = (1 << 48) - 1
PRESETS = MappingProxyType({
    "iker": 2199023255552,
    "danialves": 140737488355362,
    "carvalho": 32768,
    "terry": 137438969856,
    "fabregas": 5243008,
    "kaka": 134219140,
    "ronaldo": 35218731827712,
    "messi": 70368747327624,
    "rooney": 2753024,
})


def _bit(key):
    if type(key) is int:
        key = str(key)
    if not isinstance(key, str) or key not in LABELS:
        raise ValueError("Chave de movimento inválida. Use 4000 a 4047.")
    return 1 << (int(key) - 4000)


@dataclass(frozen=True)
class PreferredMoves:
    mask: int

    def __post_init__(self):
        if type(self.mask) is not int or not 0 <= self.mask < 1 << 64:
            raise ValueError("A máscara exige um inteiro de 64 bits sem sinal")

    @classmethod
    def from_bytes(cls, raw):
        if not isinstance(raw, (bytes, bytearray)) or len(raw) != 8:
            raise ValueError("São necessários oito bytes")
        return cls(int.from_bytes(raw, "little"))

    def to_bytes(self):
        return self.mask.to_bytes(8, "little")

    @property
    def keys(self):
        return tuple(key for key in LABELS if self.selected(key))

    @property
    def hidden_bits(self):
        return tuple(i for i in range(48, 64) if self.mask & (1 << i))

    def selected(self, key):
        return bool(self.mask & _bit(key))

    def with_move(self, key, enabled=True):
        if type(enabled) is not bool:
            raise ValueError("A seleção deve ser booleana")
        bit = _bit(key)
        return PreferredMoves(self.mask | bit if enabled else self.mask & ~bit)

    def select_all(self):
        return PreferredMoves(self.mask | VISIBLE)

    def clear(self):
        return PreferredMoves(self.mask & ~VISIBLE)

    def preset(self, name):
        if not isinstance(name, str) or name.lower() not in PRESETS:
            raise ValueError("Perfil de movimentos desconhecido")
        return PreferredMoves(self.mask | PRESETS[name.lower()])

    def original_panel_mask(self):
        """RIDs 15 e 21. Simula a conversão das caixas, sem salvar o jogador."""
        return self.mask & VISIBLE

    def apply(self, *actions):
        """Ações ordenadas da linha de comando, sem escrita no jogo."""
        result = self
        for action in actions:
            if not isinstance(action, str):
                raise ValueError("Ação inválida")
            action = action.lower()
            if action == "todos":
                result = result.select_all()
            elif action == "limpar":
                result = result.clear()
            elif action in PRESETS:
                result = result.preset(action)
            elif action.startswith("remover-"):
                result = result.with_move(action[8:], False)
            else:
                result = result.with_move(action)
        return result
