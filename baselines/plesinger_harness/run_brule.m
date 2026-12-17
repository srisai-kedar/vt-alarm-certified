% Run the original Plesinger et al. 2015 entry (challenge.m, unchanged) on a list of events.
pkg load signal;
addpath([pwd '/code']);
fid = fopen(listfile); evs = textscan(fid, '%s'); fclose(fid); evs = evs{1};
for i=1:numel(evs)
  try
    challenge(['mat/' evs{i}], 'Ventricular_Tachycardia');
  catch err
    f2 = fopen('errors.txt','a'); fprintf(f2, '%s,%s\n', evs{i}, err.message); fclose(f2);
  end
end
