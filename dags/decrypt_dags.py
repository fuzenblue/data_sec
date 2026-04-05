from datetime import datetime
import base64
from pathlib import Path

import pandas as pd
from airflow import DAG
from airflow.operators.python import PythonOperator
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding


def load_encrypted_dataset_task() -> str:
    parquet_path = "/data_sec/output/healthcare_encrypted.parquet"
    if not Path(parquet_path).exists():
        raise FileNotFoundError(parquet_path)
    return parquet_path


def decrypt_sensitive_columns_task(ti) -> str:
    source_path = ti.xcom_pull(task_ids="load_encrypted_dataset")
    private_key = serialization.load_pem_private_key(
        Path("/data_sec/key/private_key.pem").read_bytes(),
        password=None,
    )
    encrypted_df = pd.read_parquet(source_path, engine="pyarrow")

    def decrypt_value(value) -> str | None:
        if value is None or pd.isna(value):
            return None

        plaintext = private_key.decrypt(
            base64.b64decode(value),
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        return plaintext.decode("utf-8")

    decrypted_df = encrypted_df.copy()
    for column in ["Name", "Age", "Medical_Condition", "Billing_Amount"]:
        if column in decrypted_df.columns:
            decrypted_df[column] = decrypted_df[column].apply(decrypt_value)

    output_path = Path("/data_sec/output/_tmp_healthcare_decrypted.parquet")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    decrypted_df.to_parquet(output_path, index=False, engine="pyarrow")
    return str(output_path)


def save_decrypted_data_task(ti) -> str:
    tmp_decrypted_path = ti.xcom_pull(task_ids="decrypt_sensitive_columns")
    decrypted_df = pd.read_parquet(tmp_decrypted_path, engine="pyarrow")
    output_path = Path("/data_sec/output/healthcare_decrypted.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    decrypted_df.to_csv(output_path, index=False)
    return str(output_path)


with DAG(
    dag_id="decrypt_dags",
    description="Decrypt healthcare Parquet data and export CSV",
    start_date=datetime(2025, 1, 1),
    schedule=None,
    catchup=False,
    tags=["healthcare", "decryption", "rsa"],
) as dag:
    load_encrypted_step = PythonOperator(task_id="load_encrypted_dataset", python_callable=load_encrypted_dataset_task)
    decrypt_columns_step = PythonOperator(task_id="decrypt_sensitive_columns", python_callable=decrypt_sensitive_columns_task)
    save_decrypted_step = PythonOperator(task_id="save_decrypted_data", python_callable=save_decrypted_data_task)

    load_encrypted_step >> decrypt_columns_step >> save_decrypted_step
