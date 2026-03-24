import os 
import pandas as pd 
from sqlalchemy import create_engine, text
from pathlib import Path

# --- path to existing database file ---
db_path = Path("/Users/luke_dev/Documents/MYRIAD_lammps_runs/nvt_runs/db_runs/langevin_runs/n_mol_converge/DB_nmols_converge_test_run_n_mols_range_63_5696_tstep_1e-05__mass_1_stiff_0.25_2.0_1_strain_100_T_1_R_0.1_R_n_1/lammps_n_mol_converge.db")

engine = create_engine(f"sqlite:///{db_path}", echo=True)

with engine.connect() as conn:
    # 1. what tables exist?
    result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table';"))
    print("Tables:", [row[0] for row in result])


# # select all the K=1 runs 
# with engine.connect() as conn: # connect to the DB
#      result = conn.execute(text(""" 
#         SELECT thermo.*, runs.K
#         FROM thermo
#         JOIN runs ON thermo.run_id = runs.run_id   
#         WHERE runs.K = 1.0
#         ORDER BY thermo.run_id, thermo.step
#         """))  # sends querey to database
     

query = """
    SELECT thermo.step, thermo.press, thermo.run_id, runs.K, runs.box_size, runs.realisation_number
    FROM thermo
    JOIN runs ON thermo.run_id = runs.run_id
    WHERE runs.K = 1.0
    ORDER BY thermo.run_id, thermo.step
"""
df = pd.read_sql(query, engine)

print(df.shape)
print(df.head(1000))

mean_df = (
    df.groupby(["K", "box_size", "step"], as_index=False)["press"]
      .mean()
      .rename(columns={"press": "mean_press"})
)

mean_df.head(1000)
print(mean_df.shape)

import matplotlib.pyplot as plt

for box_size, group in mean_df.groupby("box_size"):
    plt.plot(group["step"], group["mean_press"], label=f"L={box_size}")

plt.xlabel("step")
plt.ylabel("mean press")
plt.legend()
plt.show()

query = """
    SELECT thermo.step, thermo.pot_eng, thermo.run_id, runs.K, runs.box_size, runs.realisation_number
    FROM thermo
    JOIN runs ON thermo.run_id = runs.run_id
    WHERE runs.K = 1.0
    ORDER BY thermo.run_id, thermo.step
"""


df_PE=pd.read_sql(query,engine)


mean_df_PE = (
    df_PE.groupby(["K", "box_size", "step"], as_index=False)["pot_eng"]
      .mean()
      .rename(columns={"pot_eng": "mean_pot_eng"})
)

for box_size, group in mean_df_PE.groupby("box_size"):
    plt.plot(group["step"], group["mean_pot_eng"], label=f"L={box_size}")

plt.xlabel("step")
plt.ylabel("mean pot eng")
plt.legend()
plt.show()