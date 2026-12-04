"""
Suavizacao no tempo, para um quadro ruim nao virar alerta.
Cada pessoa e acompanhada de um quadro para o outro (pela sobreposicao das caixas). O estado de cada EPI
so muda depois de N quadros analisados seguidos, e a falta so vira incidente depois de X segundos continuos.

Camada MVC: Controller (servico de visao computacional usado pelas rotas).
"""

from app.visao.epi import PessoaEpi
from app.visao.filtros import sobreposicao

PADRAO_SUAVIZACAO = {
    "quadros_para_mudar": 5,  # quadros analisados seguidos para o estado de um EPI mudar
    "segundos_de_ausencia": 3,  # ausencia continua antes de gerar incidente
    "segundos_sem_ver": 2,  # pessoa sumida por mais que isso e esquecida
}
SOBREPOSICAO_MINIMA = 0.3  # para considerar que e a mesma pessoa do quadro anterior


class _EstadoEpi:
    def __init__(self):
        self.estavel = None  # True (usando), False (ausente) ou None (ainda analisando)
        self.candidato = None
        self.seguidos = 0
        self.candidato_desde = 0.0
        self.ausente_desde = None

    def observar(self, usando: bool, agora: float, quadros: int):
        if usando == self.estavel:
            self.candidato, self.seguidos = None, 0
            return
        if usando != self.candidato:
            self.candidato, self.seguidos, self.candidato_desde = usando, 0, agora
        self.seguidos += 1
        if self.seguidos >= quadros:
            self.estavel = usando
            self.ausente_desde = None if usando else self.candidato_desde
            self.candidato, self.seguidos = None, 0


class _Trilha:
    def __init__(self, caixa):
        self.caixa = caixa
        self.visto_em = 0.0
        self.epis: dict[str, _EstadoEpi] = {}


class Suavizador:
    """Um por camera."""

    def __init__(self, config: dict | None = None):
        config = {**PADRAO_SUAVIZACAO, **(config or {})}
        self.quadros = max(1, int(config["quadros_para_mudar"]))
        self.segundos = float(config["segundos_de_ausencia"])
        self.esquecer = float(config["segundos_sem_ver"])
        self._trilhas: list[_Trilha] = []

    def atualizar(self, pessoas: list[PessoaEpi], agora: float) -> tuple[list[PessoaEpi], list[PessoaEpi]]:
        """
        Recebe a leitura crua do quadro e devolve (estaveis, em_falta):
        estaveis = cada pessoa com o estado suavizado (True, False ou None = analisando);
        em_falta = so as que ja estao sem algum EPI ha tempo suficiente para virar incidente.
        """
        self._trilhas = [t for t in self._trilhas if agora - t.visto_em <= self.esquecer]
        pares = sorted(
            (
                (sobreposicao(p.caixa, t.caixa), i, j)
                for i, p in enumerate(pessoas)
                for j, t in enumerate(self._trilhas)
            ),
            reverse=True,
        )
        donos, usadas = {}, set()
        for valor, i, j in pares:
            if valor >= SOBREPOSICAO_MINIMA and i not in donos and j not in usadas:
                donos[i] = self._trilhas[j]
                usadas.add(j)

        estaveis, em_falta = [], []
        for i, pessoa in enumerate(pessoas):
            trilha = donos.get(i)
            if trilha is None:
                trilha = _Trilha(pessoa.caixa)
                self._trilhas.append(trilha)
            trilha.caixa, trilha.visto_em = pessoa.caixa, agora
            for epi, usando in pessoa.usando.items():
                trilha.epis.setdefault(epi, _EstadoEpi()).observar(usando, agora, self.quadros)
            estado = {epi: trilha.epis[epi].estavel for epi in pessoa.usando}
            estaveis.append(PessoaEpi(pessoa.caixa, pessoa.confianca, estado))

            ausentes = [epi for epi, ok in estado.items() if ok is False]
            maduras = [epi for epi in ausentes if agora - trilha.epis[epi].ausente_desde >= self.segundos]
            # com outro EPI tambem ausente mas ainda no prazo, espera: sai um alerta so ("capacete e oculos")
            if maduras and len(maduras) == len(ausentes):
                em_falta.append(PessoaEpi(pessoa.caixa, pessoa.confianca, {epi: epi not in maduras for epi in estado}))
        return estaveis, em_falta
