import os 
import glob 
import pandas as pd 
from sqlalchemy import create_engine, text

# creating database from lammps log files 
# only need to run this script once to create the database

path_2_files="/Users/luke_dev/Documents/MYRIAD_lammps_runs/nvt_runs/db_runs/langevin_runs/n_mol_converge/DB_nmols_converge_test_run_n_mols_range_63_5696_tstep_1e-05__mass_1_stiff_0.25_2.0_1_strain_100_T_1_R_0.1_R_n_1"
os.chdir(path_2_files)
print(os.getcwd())

# finding file names 
log_file_string="log.*"
file_names=glob.glob(log_file_string)


def find_thermo_headers(file_names):
    headers = []
    for file in file_names:
        with open(file, "r") as f:
            for i, line in enumerate(f):
                line = line.strip()

                if line.startswith("Step"):
                    headers.append((i, line))

    return headers

headers=find_thermo_headers(file_names)

# checking all thermo files have the same output columns 
def check_consistent_header(headers):

    headers_unique=list(dict.fromkeys(headers)) # turn into dict where each list item is a key, keys are unique so only unique entries of list returned , then make list again
    
    if len(headers_unique)==1:
       print("All files have consistent thermo column labels, one unique found: ", headers_unique)
    else:
       raise ValueError(" inconsistent thermo headers found")

check_consistent_header(headers)


# need to sort the files into their data sets based on parameters so they can be loaded into the database. 
def extract_thermo_block(filepath):
    data = []
    reading = False
    columns = None

    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()

            # --- detect thermo header ---
            if line.startswith("Step"):
                columns = line.split()
                reading = True
                continue

            # --- read data rows ---
            if reading:
                # stop when block ends
                if line == "" or not line[0].isdigit():
                    break

                values = line.split()

                # convert to correct types
                row = {
                    col: float(val) if col != "Step" else int(val)
                    for col, val in zip(columns, values)
                }

                data.append(row)

    return data


all_dfs=[]
run_meta_data_list=[]
for i, file in enumerate(file_names):

    File_name_inputs = file.split('_')

    K = File_name_inputs[-1]
    box_size = File_name_inputs[13]
    realisation_number = File_name_inputs[12]
    unique_run_id = File_name_inputs[11]

    # --- metadata ---
    run_meta_data = {
        "run_id": i, # index for matching meta data to thermo data 
        "unique_run_id": unique_run_id,
        "realisation_number": int(realisation_number),
        "K": float(K),
        "box_size": int(box_size)
    }

    run_meta_data_list.append(run_meta_data)

    # --- thermo data ---
    data = extract_thermo_block(file)
    df = pd.DataFrame(data)
    # renaming colums to make them SQL valid 
    df = df.rename(columns={
        "Step": "step",
        "KinEng": "kin_eng",
        "PotEng": "pot_eng",
        "Press": "press",
        "c_myTemp": "temp",
        "TotEng": "tot_eng",
        "Econserve": "econserve",
        "c_VACF[4]": "vacf"
    })

    df["run_id"] = i   

    all_dfs.append(df)


df_all = pd.concat(all_dfs, ignore_index=True)
meta_data_df = pd.DataFrame(run_meta_data_list)
print(df_all.head())
print(meta_data_df.head())
print(df_all.shape)


# creating SQL database
engine = create_engine("sqlite:///lammps_n_mol_converge.db", echo=True)

# creating tables 
def create_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS runs (
                run_id INTEGER PRIMARY KEY,
                unique_run_id TEXT,
                realisation_number INTEGER,
                K REAL,
                box_size INTEGER
            )
        """))

        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS thermo (
                id INTEGER PRIMARY KEY,
                run_id INTEGER,
                step INTEGER,
                kin_eng REAL,
                pot_eng REAL,
                press REAL,
                temp REAL,
                tot_eng REAL,
                econserve REAL,
                vacf REAL,
                FOREIGN KEY(run_id) REFERENCES runs(run_id)
            )
        """))


create_tables(engine)

# insert data frames to tables 
meta_data_df.to_sql("runs", engine, if_exists="replace", index=False)
df_all.to_sql("thermo", engine, if_exists="replace", index=False)


with engine.connect() as conn:
    result = conn.execute(text("SELECT COUNT(*) FROM runs"))
    print("Number of runs:", result.scalar())

    result = conn.execute(text("SELECT COUNT(*) FROM thermo"))
    print("Number of thermo rows:", result.scalar())