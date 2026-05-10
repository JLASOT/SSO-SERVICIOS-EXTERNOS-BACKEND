# apps/integraciones/services/mock_informix.py

MOCK_USUARIOS_INFORMIX = {
    # =========================================================
    # ESTUDIANTES (Con los 13 campos de la especificación UAGRM)
    # =========================================================
    "21500128": {
        "rol": "estudiante",
        "password": "uni123",
        "numero_registro": "21500128",
        "nombre": "Jose",
        "apellido": "Pérez",
        "carnet_identidad": "8765432",
        "estado_academico": "Activo",
        "fecha_nacimiento": "2000-05-14",
        "direccion": "Av. Busch 4to Anillo",
        "sexo": "M",
        "carrera_id": "187",
        "facultad_id": "10",
        "plan_carrera": "187-3",
        "email": "juan.perez@uagrm.edu.bo",
        "celular": "76543210"
    },
    "21500123": {
        "rol": "estudiante",
        "password": "uni123",
        "numero_registro": "21500123",
        "nombre": "María",
        "apellido": "Gómez",
        "carnet_identidad": "9876543",
        "estado_academico": "Activo",
        "fecha_nacimiento": "2001-08-22",
        "direccion": "Plan 3000, Calle 2",
        "sexo": "F",
        "carrera_id": "187",
        "facultad_id": "10",
        "plan_carrera": "187-4, 187-3", # Ejemplo de la imagen
        "email": "maria.gomez@uagrm.edu.bo",
        "celular": "71122334"
    },
    "11111111": {
        "rol": "estudiante",
        "password": "uni123",
        "numero_registro": "11111111",
        "nombre": "Marta",
        "apellido": "Rojas",
        "carnet_identidad": "1122334",
        "estado_academico": "Egresado",
        "fecha_nacimiento": "1998-11-05",
        "direccion": "Villa Primero de Mayo",
        "sexo": "F",
        "carrera_id": "188",
        "facultad_id": "10",
        "plan_carrera": "188-2",
        "email": "marta@uagrm.edu.bo",
        "celular": "79988776"
    },

    # =========================================================
    # DOCENTES (Datos básicos para pruebas futuras)
    # =========================================================
    "9000123": {
        "rol": "docente",
        "password": "uni123",
        "identificador": "9000123",
        "nombre": "Carlos",
        "apellido": "Mendoza",
        "carnet_identidad": "3344556",
        "email": "carlos.mendoza@uagrm.edu.bo",
        "facultad_id": "10",
        "tipo_contrato": "Titular"
    },

    # =========================================================
    # ADMINISTRATIVOS (Datos básicos para pruebas futuras)
    # =========================================================
    "8000456": {
        "rol": "administrativo",
        "password": "uni123",
        "identificador": "8000456",
        "nombre": "Ana",
        "apellido": "Suárez",
        "carnet_identidad": "5566778",
        "email": "ana.suarez@uagrm.edu.bo",
        "cargo": "Secretaria Académica",
        "departamento": "Kardex FICCT"
    }
}