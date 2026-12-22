# 学習地図の出典と読み方

海岸線、地形のおおよその範囲、湖と河川は [Natural Earth](https://www.naturalearthdata.com/) の縮尺 **5,000 万分の 1** のデータを使用。データは [パブリックドメイン](https://www.naturalearthdata.com/about/terms-of-use/) です。

* [陸地](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_land.geojson)と[湖](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_lakes.geojson)
* [河川](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_rivers_lake_centerlines.geojson)からナイル川とその主な支流
* [自然地域](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_geography_regions_polys.geojson)からサハラ砂漠、サヘル、コンゴ盆地、グレートアーテジアン盆地
* [海域](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_geography_marine_polys.geojson)からグレートバリアリーフ

`coasts.json` は教材の範囲を切り出し、線を簡略化し、座標を小数第 2 位に丸めた経度・緯度の点列です。日付変更線付近で太平洋の島々が分断されないように、西経の一部は 360 度を加えて収録しています。地図は `maps.py` で描画します。等間隔の経緯線は 15 度ごと、赤の破線は赤道です。

色の境目は学習用の概略です。グレートバリアリーフの色は、サンゴ礁が点在する海域を表します。小島は一部省略し、ツバルの位置はフナフティ付近を拡大した点で示しました。地名と引き出し線、位置を問う記号はこの教材用に配置しています。
