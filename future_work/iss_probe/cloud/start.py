import subprocess,os
if not os.path.exists('/content/started'):
    open('/content/started','w').close()
    subprocess.Popen('bash /content/go.sh > /content/go.log 2>&1; echo EXIT $? >> /content/go.log',shell=True,start_new_session=True,cwd='/content')
print('STARTED')
