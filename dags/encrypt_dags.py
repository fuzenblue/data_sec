from datetime import datetime
import base64
from pathlib import Path

import pandas as pd
from airflow import DAG
from airflow.operators.python import PythonOperator
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding


def load_data() -> str:
    csv_path = "/data_sec/raw_data/healthcare_dataset.csv"
    if not Path(csv_path).exists():
        raise FileNotFoundError(csv_path)
    return csv_path


def encrypt_sensitive_columns(ti) -> str:
    csv_path = ti.xcom_pull(task_ids="load_data")
    public_key = serialization.load_pem_public_key(Path("/data_sec/key/public_key.pem").read_bytes())
    df = pd.read_csv(csv_path)

    def encrypt_value(value) -> str | None:
        if value is None or pd.isna(value):
            return None

        ciphertext = public_key.encrypt(
            str(value).encode("utf-8"),
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        return base64.b64encode(ciphertext).decode("utf-8")

    encrypted_df = df.copy()
    for column in ["Name", "Age", "Medical Condition", "Billing Amount"]:
        if column in encrypted_df.columns:
            encrypted_df[column] = encrypted_df[column].apply(encrypt_value)

    if "Medical Condition" in encrypted_df.columns:
        encrypted_df = encrypted_df.rename(columns={"Medical Condition": "Medical_Condition"})
    if "Billing Amount" in encrypted_df.columns:
        encrypted_df = encrypted_df.rename(columns={"Billing Amount": "Billing_Amount"})

    output_path = Path("/data_sec/output/_tmp_healthcare_encrypted.parquet")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    encrypted_df.to_parquet(output_path, index=False, engine="pyarrow")
    return str(output_path)


def save_encrypted_parquet(ti) -> str:
    tmp_encrypted_path = ti.xcom_pull(task_ids="encrypt_sensitive_columns")
    encrypted_df = pd.read_parquet(tmp_encrypted_path, engine="pyarrow")
    output_path = Path("/data_sec/output/healthcare_encrypted.parquet")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    encrypted_df.to_parquet(output_path, index=False, engine="pyarrow")
    return str(output_path)


with DAG(
    dag_id="encrypt_dags",
    description="Encrypt healthcare data to Parquet using existing RSA keys",
    start_date=datetime(2025, 1, 1),
    schedule=None,
    catchup=False,
    tags=["healthcare", "encryption", "rsa"],
) as dag:
    load_data_step = PythonOperator(task_id="load_data", python_callable=load_data)
    encrypt_columns_step = PythonOperator(task_id="encrypt_sensitive_columns", python_callable=encrypt_sensitive_columns)
    save_encrypted_step = PythonOperator(task_id="save_encrypted_parquet", python_callable=save_encrypted_parquet)

    load_data_step >> encrypt_columns_step >> save_encrypted_step
