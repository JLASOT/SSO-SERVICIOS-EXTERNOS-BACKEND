import hashlib
from typing import Tuple, Dict, Any
from django.conf import settings
# from core.db.informix_conexion import Conexion_informix_alias
# import IfxPy

from apps.integraciones.services.mock_informix import MOCK_USUARIOS_INFORMIX

class IUsuarioRepository:
    """Interfaz (Contrato) que deben cumplir todas las implementaciones de BD"""
    def validar_usuario_sso(self, codigo_usuario: str, password_plano: str) -> Tuple[str, str, str, str]:
        raise NotImplementedError

    def obtener_datos_perfil(self, codigo_usuario: str, campos_permitidos: list) -> Dict[str, Any]:
        raise NotImplementedError


# --- IMPLEMENTACIÓN 1: EL MOCK (Para desarrollo actual) ---
class MockUsuarioRepository(IUsuarioRepository):
    def validar_usuario_sso(self, codigo_usuario: str, password_plano: str) -> Tuple[str, str, str, str]:
        
        usuario_db = MOCK_USUARIOS_INFORMIX.get(codigo_usuario)
        
        if not usuario_db:
            return 'F', '', '', 'USUARIO NO EXISTE'
            
        if usuario_db.get("password") == password_plano:
            # Simulamos el mapeo de roles
            rol = usuario_db.get("rol", "estudiante")
            tipo_map = {'autoridad': '0', 'administrativo': '1', 'docente': '2', 'estudiante': '3'}
            tipo_char = tipo_map.get(rol, '3')
            return 'T', tipo_char, rol, 'ACCESO CORRECTO'
            
        return 'F', '', '', 'CLAVE INCORRECTA'

    def obtener_datos_perfil(self, codigo_usuario: str, campos_permitidos: list) -> Dict[str, Any]:
        usuario_db = MOCK_USUARIOS_INFORMIX.get(codigo_usuario)
        if not usuario_db or not campos_permitidos:
            return {}
        return {campo: usuario_db[campo] for campo in campos_permitidos if campo in usuario_db}


# --- IMPLEMENTACIÓN 2: INFORMIX REAL (Para producción) ---
class InformixUsuarioRepository(IUsuarioRepository):
    def validar_usuario_sso(self, codigo_usuario: str, password_plano: str) -> Tuple[str, str, str, str]:

        import IfxPy
        from core.db.informix_conexion import Conexion_informix_alias

        password_md5 = hashlib.md5(password_plano.encode('utf-8')).hexdigest()
        sql = "EXECUTE FUNCTION fn_validar_usuario_perfil_web(?, ?);"
        
        try:
            with Conexion_informix_alias("WEBSITE") as conn:
                stmt = IfxPy.prepare(conn, sql)
                if not stmt: return 'F', '', '', 'Error preparando SQL'
                
                result = IfxPy.execute(stmt, (int(codigo_usuario), password_md5))
                if not result: return 'F', '', '', 'Error ejecutando SQL'
                
                row = IfxPy.fetch_tuple(stmt)
                if row:
                    valido = row[0].strip() if row[0] else 'F'
                    tipo = row[1].strip() if row[1] else ''
                    desc = row[2].strip() if row[2] else ''
                    msg = row[3].strip() if row[3] else ''
                    return valido, tipo, desc, msg
                return 'F', '', '', 'Sin respuesta'
        except Exception as e:
            return 'F', '', '', f"Error DB: {str(e)}"

    def obtener_datos_perfil(self, codigo_usuario: str, campos_permitidos: list) -> Dict[str, Any]:

        import IfxPy
        from core.db.informix_conexion import Conexion_informix_alias

        if not campos_permitidos: return {}
        campos_sql = ", ".join(campos_permitidos)
        sql = f"SELECT {campos_sql} FROM scusr WHERE scusrcusr = ?"
        
        try:
            with Conexion_informix_alias("WEBSITE") as conn:
                stmt = IfxPy.prepare(conn, sql)
                if not IfxPy.execute(stmt, (int(codigo_usuario),)): return {}
                
                num_cols = IfxPy.num_fields(stmt)
                columns = [IfxPy.field_name(stmt, i).strip().lower() for i in range(num_cols)]
                
                row = IfxPy.fetch_tuple(stmt)
                if row:
                    cleaned_row = tuple(val.strip() if isinstance(val, str) else val for val in row)
                    return dict(zip(columns, cleaned_row))
                return {}
        except Exception:
            return {}


# --- EL INYECTOR (FACTORY) ---
def get_identidad_repository() -> IUsuarioRepository:
    """Devuelve la implementación correcta según el .env"""
    usar_mock = getattr(settings, 'USE_MOCK_INFORMIX', True)
    if usar_mock:
        print("🟢 SSO Inicializado: Usando MOCK Repository")
        return MockUsuarioRepository()
    print("🔴 SSO Inicializado: Usando INFORMIX Real")
    return InformixUsuarioRepository()