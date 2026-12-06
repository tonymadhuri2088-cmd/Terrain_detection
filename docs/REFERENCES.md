# References

1. Zhang, K., Chen, S.-C., Whitman, D., Shyu, M.-L., Yan, J., Zhang, C. (2003). A progressive morphological filter for removing nonground measurements from airborne LIDAR data. *IEEE Transactions on Geoscience and Remote Sensing* 41(4), 872-882. (PMF baseline; the implementation in `filters.py` is our own.)
2. Vosselman, G. (2000). Slope based filtering of laser altimetry data. *International Archives of Photogrammetry and Remote Sensing* 33(B3/2), 935-942. (slope filter baseline, own implementation.)
3. Sithole, G., Vosselman, G. (2004). Experimental comparison of filter algorithms for bare-earth extraction from airborne laser scanning point clouds. *ISPRS Journal of Photogrammetry and Remote Sensing* 59(1-2), 85-101. (ISPRS Filtertest benchmark and the Type I / Type II error definitions.)
4. ISPRS WG III/3 Filtertest data: https://www.utwente.nl/en/itc/isprs/wgIII-3/filtertest/ (15 labelled reference samples).
5. USGS 3D Elevation Program (3DEP) lidar point cloud, tile USGS_LPC_CA_NoCAL_3DEP_Supp_Funding_2018_D18_w2278n1955 (San Francisco, 2018).
6. Besag, J. (1986). On the statistical analysis of dirty pictures. *Journal of the Royal Statistical Society B* 48(3), 259-302. (Iterated conditional modes, used for the label update.)

All code in this repository was written for this project; the algorithms above are cited as the methods that were implemented or compared.
