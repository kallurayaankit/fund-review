CREATE TABLE positions(fund TEXT, asset TEXT, weight_bp INTEGER CHECK(weight_bp BETWEEN 0 AND 10000));
INSERT INTO positions VALUES
 ('CORE','A',6000),('CORE','B',4000),
 ('GAP','A',5000),('GAP','B',4800),
 ('TILT','A',7000),('TILT','B',3000),
 ('COPY','A',5000),('COPY','A',5000);
