
def generate_test_cases(requirement):
    """
    Genera casos de prueba a partir de un requerimiento.
    """

    title = requirement.title.lower()
    description = requirement.description.lower()

    test_cases = [
        {
            "title": f"Validar escenario correcto: {requirement.title}",
            "description": (
                f"Verificar que el sistema cumpla correctamente "
                f"con el requerimiento: {requirement.description}"
            ),
            "test_type": "positive",
            "expected_result": (
                "El sistema debe ejecutar correctamente "
                "la funcionalidad solicitada."
            )
        },
        {
            "title": f"Validar escenario incorrecto: {requirement.title}",
            "description": (
                f"Verificar que el sistema controle los datos "
                f"incorrectos relacionados con: {requirement.title}"
            ),
            "test_type": "negative",
            "expected_result": (
                "El sistema debe rechazar los datos incorrectos "
                "y mostrar un mensaje de validación."
            )
        },
        {
            "title": f"Validar valores límite: {requirement.title}",
            "description": (
                f"Evaluar los límites y condiciones extremas "
                f"de la funcionalidad: {requirement.title}"
            ),
            "test_type": "boundary",
            "expected_result": (
                "El sistema debe manejar correctamente "
                "los valores límite sin generar errores."
            )
        }
    ]

    if "inicio de sesión" in title or "login" in title:
        test_cases[1]["description"] = (
            "Intentar iniciar sesión utilizando credenciales incorrectas."
        )
        test_cases[1]["expected_result"] = (
            "El sistema debe rechazar el acceso y mostrar un mensaje "
            "de credenciales inválidas."
        )

        test_cases[2]["description"] = (
            "Intentar iniciar sesión con campos vacíos o incompletos."
        )
        test_cases[2]["expected_result"] = (
            "El sistema debe solicitar los campos obligatorios "
            "y evitar el acceso."
        )

    return test_cases
