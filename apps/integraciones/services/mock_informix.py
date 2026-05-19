# apps/integraciones/services/mock_informix.py

MOCK_USUARIOS_INFORMIX = {
    # =========================================================
    # ESTUDIANTES (Con los campos exactos de la consulta Informix UAGRM)
    # =========================================================
    "21500128": {
        "rol": "estudiante",
        "password": "uni123",
        
        # --- Contacto y Género ---
        "email": "juan.perez@uagrm.edu.bo",
        "genero": "M",
        
        # --- Datos personales ---
        "numero_registro": "21500128",
        "nombre": "Jose",
        "apellido": "Pérez",
        "carnet_identidad": "8765432",
        "fecha_nacimiento": "2000-05-14",
        "direccion": "Av. Busch 4to Anillo", # Campo extra del SQL
        "celular": "76543210",
        
        # --- Datos académicos asociados ---
        "estado_academico": "ACTIVO",        # Derivado del SQL (f_es_egresado / f_es_titulado)
        "codigo_carrera": "187",
        "nombre_carrera": "INGENIERÍA INFORMÁTICA",
        "tipo_carrera": "ORIGEN",            # A: ORIGEN, P: PARALELA
        "nivel_carrera": "LICENCIATURA",
        "modalidad_carrera": "PRESENCIAL",
        "titulo_otorgado": "LICENCIADO EN INGENIERÍA INFORMÁTICA",
        "nombre_facultad": "FACULTAD DE INGENIERIA EN CIENCIAS DE LA COMPUTACION Y TELECOMUNICACIONES",
        "sigla_facultad": "FICCT"
    },
    "21500123": {
        "rol": "estudiante",
        "password": "uni123",
        "email": "maria.gomez@uagrm.edu.bo",
        "genero": "F",
        "numero_registro": "21500123",
        "nombre": "María",
        "apellido": "Gómez",
        "carnet_identidad": "9876543",
        "fecha_nacimiento": "2001-08-22",
        "direccion": "Plan 3000, Calle 2",
        "celular": "71122334",
        "estado_academico": "ACTIVO",
        "codigo_carrera": "188",
        "nombre_carrera": "INGENIERÍA DE SISTEMAS",
        "tipo_carrera": "PARALELA",          
        "nivel_carrera": "LICENCIATURA",
        "modalidad_carrera": "PRESENCIAL",
        "titulo_otorgado": "INGENIERO DE SISTEMAS",
        "nombre_facultad": "FACULTAD DE INGENIERIA EN CIENCIAS DE LA COMPUTACION Y TELECOMUNICACIONES",
        "sigla_facultad": "FICCT"
    },
    "11111111": {
        "rol": "estudiante",
        "password": "uni123",
        "email": "marta@uagrm.edu.bo",
        "genero": "F",
        "numero_registro": "11111111",
        "nombre": "Marta",
        "apellido": "Rojas",
        "carnet_identidad": "1122334",
        "fecha_nacimiento": "1998-11-05",
        "direccion": "Villa Primero de Mayo",
        "celular": "79988776",
        "estado_academico": "EGRESADO",      
        "codigo_carrera": "188",
        "nombre_carrera": "INGENIERÍA DE SISTEMAS",
        "tipo_carrera": "ORIGEN",
        "nivel_carrera": "LICENCIATURA",
        "modalidad_carrera": "PRESENCIAL",
        "titulo_otorgado": "INGENIERO DE SISTEMAS",
        "nombre_facultad": "FACULTAD DE INGENIERIA EN CIENCIAS DE LA COMPUTACION Y TELECOMUNICACIONES",
        "sigla_facultad": "FICCT"
    },
    
    # =========================================================
    # NUEVOS ESTUDIANTES FALSOS (Para pruebas)
    # =========================================================
    "22001122": {
        "rol": "estudiante",
        "password": "uni123",
        "email": "carlos.mamani@uagrm.edu.bo",
        "genero": "M",
        "numero_registro": "22001122",
        "nombre": "Carlos",
        "apellido": "Mamani",
        "carnet_identidad": "4455667",
        "fecha_nacimiento": "2002-03-10",
        "direccion": "Av. Santos Dumont 5to Anillo",
        "celular": "70011223",
        "estado_academico": "ACTIVO",      
        "codigo_carrera": "189",
        "nombre_carrera": "INGENIERÍA EN REDES Y TELECOMUNICACIONES",
        "tipo_carrera": "ORIGEN",
        "nivel_carrera": "LICENCIATURA",
        "modalidad_carrera": "PRESENCIAL",
        "titulo_otorgado": "INGENIERO EN REDES Y TELECOMUNICACIONES",
        "nombre_facultad": "FACULTAD DE INGENIERIA EN CIENCIAS DE LA COMPUTACION Y TELECOMUNICACIONES",
        "sigla_facultad": "FICCT"
    },
    "21900555": {
        "rol": "estudiante",
        "password": "uni123",
        "email": "laura.vaca@uagrm.edu.bo",
        "genero": "F",
        "numero_registro": "21900555",
        "nombre": "Laura",
        "apellido": "Vaca",
        "carnet_identidad": "1231234",
        "fecha_nacimiento": "1999-12-01",
        "direccion": "Doble Vía La Guardia km 6",
        "celular": "78899001",
        "estado_academico": "TITULADO",      
        "codigo_carrera": "187",
        "nombre_carrera": "INGENIERÍA INFORMÁTICA",
        "tipo_carrera": "ORIGEN",
        "nivel_carrera": "LICENCIATURA",
        "modalidad_carrera": "PRESENCIAL",
        "titulo_otorgado": "LICENCIADO EN INGENIERÍA INFORMÁTICA",
        "nombre_facultad": "FACULTAD DE INGENIERIA EN CIENCIAS DE LA COMPUTACION Y TELECOMUNICACIONES",
        "sigla_facultad": "FICCT"
    },

    # =========================================================
    # DOCENTES Y ADMINISTRATIVOS (Se mantienen igual)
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