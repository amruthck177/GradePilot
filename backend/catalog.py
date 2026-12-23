"""VTU 2022 AIML pilot catalog; source URLs in docs/SPEC.md."""
FIRST_YEAR={1:{"BMATS101":4,"BPHYS102":4,"BPOPS103":3,"BENGK106":1,"BKSKK107":1,"BKBKK107":1,"BICOK107":1,"BPWSK106":1,"BIDTK158":1,"BSFHK158":1,"BCHES102":4,"BCEDK103":3},2:{"BMATS201":4,"BCHES202":4,"BCEDK203":3,"BPWSK206":1,"BICOK207":1,"BSFHK258":1,"BENGK206":1,"BKBKK207":1,"BKSKK207":1,"BIDTK258":1,"BPHYS202":4,"BPOPS203":3}}
CATALOG={**FIRST_YEAR,3:{"BCS301":4,"BCS302":4,"BCS303":4,"BCS304":3,"BCSL305":1,"BSCK307":1,"BPEK359":0,"BNSK359":0,"BYOK359":0,"BCS358C":1,"BCSL358C":1,"BCSL358A":1,"BAI358B":1,"BALI358D":1,"BCS306A":3,"BDS306B":3,"BDS306C":3,"BAI306D":3},4:{"BCS401":3,"BAD402":4,"BCS403":4,"BCSL404":1,"BBOC407":2,"BUHK408":1,"BPEK459":0,"BNSK459":0,"BYOK459":0,"BCS405A":3,"BAI405B":3,"BCS405C":3,"BAI405D":3,"BDSL456A":1,"BDSL456B":1,"BDSL456C":1,"BDSL456D":1}}
# Pilot exact-code entries only, not arbitrary pattern matching.
CATALOG[1].update({"BESCK104C":3,"BETCK105E":3})
CATALOG[2].update({"BPLCK205B":3,"BESCK204D":3})
EXPECTED={1:20,2:20,3:21,4:19}
ALIASES={"BCS358C":"BCSL358C"}
PORTALS=[
 {"semester":1,"session":"December 2024 / January 2025","type":"regular","url":"https://results.vtu.ac.in/indexD4J5.php"},
 {"semester":2,"session":"June / July 2025","type":"regular","url":"https://results.vtu.ac.in/indexJJ25.php"},
 {"semester":3,"session":"December 2025 / January 2026","type":"regular","url":"https://results.vtu.ac.in/indexD5J6.php"},
 {"semester":4,"session":"May / June 2026","type":"regular","url":"https://results.vtu.ac.in/indexMJ26.php"},
 {"semester":None,"session":"Summer 2025","type":"summer","url":"https://results.vtu.ac.in/SEcbcs25/index.php"},
]
SOURCES={"curriculum":"https://vtu.ac.in/pdf/2022_3to8/38aimlsch.pdf","first_year":"https://vtu.ac.in/pdf/2022syll/csesch.pdf","regulations":"https://vtu.ac.in/wp-content/uploads/2023/05/Regulations-Clr-BE-BTECH-2022-611-02052023.pdf","circulars":"https://vtu.ac.in/en/category/examination/","timetables":"https://vtu.ac.in/category/time-table/","calendar":"https://vtu.ac.in/academic-calendar/"}
