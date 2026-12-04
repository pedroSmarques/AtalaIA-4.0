"""
Consultas da tabela Camera.

Camada MVC: Model (DAO: consultas ao banco).
"""

from sqlalchemy.orm import Session

from src.models import Camera, StatusCameraEnum


class CameraDAO:
    """Consultas de cameras. Recebe a sessao do banco aberta por quem chama."""

    def __init__(self, db: Session):
        self.db = db

    def criar(
        self,
        codigo_identificador: str,
        url_rtsp_stream: str,
        status: StatusCameraEnum,
        fps_operacao: int,
        fk_Setor_id_setor: int,
    ) -> Camera:
        """Grava uma camera nova. Devolve a Camera com o id."""
        nova_camera = Camera(
            codigo_identificador=codigo_identificador,
            url_rtsp_stream=url_rtsp_stream,
            status=status,
            fps_operacao=fps_operacao,
            fk_Setor_id_setor=fk_Setor_id_setor,
        )
        self.db.add(nova_camera)
        self.db.commit()
        self.db.refresh(nova_camera)
        return nova_camera

    def buscar_por_id(self, id_camera: int) -> Camera | None:
        """Devolve a Camera ou None."""
        return self.db.query(Camera).filter(Camera.id_camera == id_camera).first()

    def listar_todas(self) -> list[Camera]:
        """Devolve todas as cameras."""
        return self.db.query(Camera).all()

    def listar_por_setor(self, id_setor: int) -> list[Camera]:
        """Devolve as cameras de um setor."""
        return self.db.query(Camera).filter(Camera.fk_Setor_id_setor == id_setor).all()

    def atualizar(self, id_camera: int, **campos) -> Camera | None:
        """Atualiza so os campos informados (codigo_identificador, url_rtsp_stream, status, fps_operacao, fk_Setor_id_setor)."""
        camera = self.buscar_por_id(id_camera)
        if not camera:
            return None
        for nome, valor in campos.items():
            setattr(camera, nome, valor)
        self.db.commit()
        self.db.refresh(camera)
        return camera

    def buscar_por_codigo(self, codigo: str) -> Camera | None:
        """Devolve a Camera com esse codigo ou None."""
        return self.db.query(Camera).filter(Camera.codigo_identificador == codigo).first()

    def atualizar_status(self, id_camera: int, novo_status: StatusCameraEnum) -> Camera | None:
        """Muda o status. Devolve a Camera ou None se nao existe."""
        camera = self.buscar_por_id(id_camera)
        if camera:
            camera.status = novo_status
            self.db.commit()
            self.db.refresh(camera)
        return camera

    def deletar(self, id_camera: int) -> bool:
        """Apaga a camera. Devolve True se apagou."""
        camera = self.buscar_por_id(id_camera)
        if camera:
            self.db.delete(camera)
            self.db.commit()
            return True
        return False
