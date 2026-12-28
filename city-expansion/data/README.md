# Exact generated expansion archive

The ten binary parts contain the complete generated additive road and building delta, including every chunk and the SHA-256 manifest. The compressed archive is 15,075,280 bytes.

From the repository root, reassemble and validate:

```sh
cat city-expansion/data/expansion.tar.xz.part* > expansion.tar.xz
printf '%s  %s\n' 43bae4a46ada44e9a5efc95a14e9747e295b0819cc3403756b42b4590e2c3c73 expansion.tar.xz | sha256sum -c -
tar -xJf expansion.tar.xz
```

Apply using `v12_apply_city_expansion.py` with the exact base data and rebuilt dependent paving/grass/traffic layers. See `V12_CITY_EXPANSION.md`. No game deployment is included.
