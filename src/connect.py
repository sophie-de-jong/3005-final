import os
import psycopg2

connection = psycopg2.connect(
    host="localhost",
    port="5432",
    database="healthmanagementsystem",
    user="postgres",
    password="postgres"
)