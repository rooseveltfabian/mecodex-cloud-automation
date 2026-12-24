
import os
import json

import boto3

from dotenv import load_dotenv
from botocore.exceptions import ClientError


load_dotenv()


def main():

    region = os.getenv(
        "AWS_DEFAULT_REGION", "us-east-1"
    )

    session = boto3.Session(
        region_name=region
    )

    sts = session.client("sts")
    iam = session.client("iam")
    lambda_client = session.client("lambda")

    identidad = sts.get_caller_identity()

    print("=== ENTORNO AWS LAMBDA ===")

    print(f"Cuenta AWS: {identidad['Account']}")
    print(f"Identidad: {identidad['Arn']}")
    print(f"Región: {region}")

    # 1. Consultar funciones Lambda existentes

    print("\n=== FUNCIONES LAMBDA ===")

    try:

        paginator = lambda_client.get_paginator(
            "list_functions"
        )

        funciones = [
            funcion
            for pagina in paginator.paginate()
            for funcion in pagina["Functions"]
        ]

        if not funciones:
            print("No existen funciones Lambda.")

        for funcion in funciones:

            print(
                f"Nombre: {funcion['FunctionName']}"
            )

            print(
                f"Runtime: {funcion.get('Runtime')}"
            )

            print(
                f"Rol: {funcion.get('Role')}"
            )

            print("-" * 40)

        print("Consulta de Lambda: AUTORIZADA")

    except ClientError as exc:

        print(
            "Consulta de Lambda:",
            exc.response["Error"]["Code"],
        )

    # 2. Consultar roles IAM existentes

    print("\n=== ROLES IAM ===")

    try:

        paginator = iam.get_paginator(
            "list_roles"
        )

        roles = [
            rol
            for pagina in paginator.paginate()
            for rol in pagina["Roles"]
        ]

        print(f"Total de roles: {len(roles)}")

        roles_lambda = []

        for rol in roles:

            politica = rol.get(
                "AssumeRolePolicyDocument", {}
            )

            statements = politica.get(
                "Statement", []
            )

            if isinstance(statements, dict):
                statements = [statements]

            for statement in statements:

                principal = statement.get(
                    "Principal", {}
                )

                if not isinstance(principal, dict):
                    continue

                servicios = principal.get(
                    "Service", []
                )

                if isinstance(servicios, str):
                    servicios = [servicios]

                if (
                    statement.get("Effect") == "Allow"
                    and "lambda.amazonaws.com" in servicios
                ):

                    roles_lambda.append(rol)

                    break

        print("\nRoles candidatos para AWS Lambda:")

        if not roles_lambda:
            print("No se encontraron roles candidatos.")

        for rol in roles_lambda:

            print(f"Nombre: {rol['RoleName']}")
            print(f"ARN: {rol['Arn']}")

            print("-" * 40)

    except ClientError as exc:

        print(
            "Consulta de roles:",
            exc.response["Error"]["Code"],
        )

        print(
            "Será necesario verificar los roles "
            "desde la consola de AWS."
        )

    # 3. Consultar el rol seleccionado, si existe

    role_arn = os.getenv(
        "LAMBDA_ROLE_ARN", ""
    ).strip()

    if role_arn:

        role_name = role_arn.rsplit("/", 1)[-1]

        print("\n=== ROL CONFIGURADO ===")

        try:

            respuesta = iam.get_role(
                RoleName=role_name
            )

            rol = respuesta["Role"]

            print(f"Nombre: {rol['RoleName']}")
            print(f"ARN: {rol['Arn']}")

            print("Política de confianza:")

            print(
                json.dumps(
                    rol["AssumeRolePolicyDocument"],
                    indent=4,
                    ensure_ascii=False,
                )
            )

        except ClientError as exc:

            print(
                "Consulta del rol:",
                exc.response["Error"]["Code"],
            )

    print("\nDiagnóstico completado.")


if __name__ == "__main__":
    main()
