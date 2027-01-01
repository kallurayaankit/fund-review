const lab = {
  "fixtures": "CREATE TABLE positions(fund TEXT, asset TEXT, weight_bp INTEGER CHECK(weight_bp BETWEEN 0 AND 10000));\nINSERT INTO positions VALUES\n ('CORE','A',6000),('CORE','B',4000),\n ('GAP','A',5000),('GAP','B',4800),\n ('TILT','A',7000),('TILT','B',3000),\n ('COPY','A',5000),('COPY','A',5000);\n",
  "sql": "WITH summary AS (\n SELECT fund, SUM(weight_bp) AS total_bp, MAX(weight_bp) AS largest_bp,\n        COUNT(*) - COUNT(DISTINCT asset) AS duplicates\n FROM positions WHERE fund = ? GROUP BY fund\n)\nSELECT *, total_bp != 10000 AS off_total, largest_bp > 6000 AS concentrated\nFROM summary;\n",
  "funds": {
    "CORE": {
      "rows": [
        [
          "A",
          6000
        ],
        [
          "B",
          4000
        ]
      ],
      "metrics": {
        "fund": "CORE",
        "total_bp": 10000,
        "largest_bp": 6000,
        "duplicates": 0,
        "off_total": 0,
        "concentrated": 0
      }
    },
    "GAP": {
      "rows": [
        [
          "A",
          5000
        ],
        [
          "B",
          4800
        ]
      ],
      "metrics": {
        "fund": "GAP",
        "total_bp": 9800,
        "largest_bp": 5000,
        "duplicates": 0,
        "off_total": 1,
        "concentrated": 0
      }
    },
    "TILT": {
      "rows": [
        [
          "A",
          7000
        ],
        [
          "B",
          3000
        ]
      ],
      "metrics": {
        "fund": "TILT",
        "total_bp": 10000,
        "largest_bp": 7000,
        "duplicates": 0,
        "off_total": 0,
        "concentrated": 1
      }
    },
    "COPY": {
      "rows": [
        [
          "A",
          5000
        ],
        [
          "A",
          5000
        ]
      ],
      "metrics": {
        "fund": "COPY",
        "total_bp": 10000,
        "largest_bp": 5000,
        "duplicates": 1,
        "off_total": 0,
        "concentrated": 0
      }
    }
  }
};
