import gzip
p='/mnt/d/student-mini-v1-cpu-gpu/power/gpu/p1-seed01/window.saif.gz'
text=gzip.open(p,'rt',errors='replace').read()
i=text.index('(INSTANCE vortex_physical_top_q0_inst')
print(text[i:i+800])
print('...')
# find the child
j=text.index('(INSTANCE vortex_physical_top_q0', i+10)
print(text[j:j+800])
