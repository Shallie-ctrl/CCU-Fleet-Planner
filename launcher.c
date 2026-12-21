#define UNICODE
#include <windows.h>
#include <shellapi.h>
#include <wchar.h>
static NOTIFYICONDATAW ni;
static PROCESS_INFORMATION pi;
static HANDLE show,stop,alert;
static void tip(HWND w){
 ni.cbSize=sizeof ni; ni.hWnd=w;ni.uID=1;ni.uFlags=NIF_ICON|NIF_MESSAGE|NIF_TIP;
 ni.uCallbackMessage=WM_APP+1;ni.hIcon=LoadIconW(GetModuleHandleW(NULL),MAKEINTRESOURCEW(1));
 wcscpy(ni.szTip,L"CCU Fleet Planner by CLIN");Shell_NotifyIconW(NIM_ADD,&ni);
}
static LRESULT CALLBACK proc(HWND w,UINT m,WPARAM a,LPARAM b){
 if(m==WM_APP+1){
  if(b==WM_LBUTTONUP||b==NIN_BALLOONUSERCLICK)SetEvent(show);
  if(b==WM_RBUTTONUP){
   POINT p; GetCursorPos(&p);HMENU menu=CreatePopupMenu();
   AppendMenuW(menu,0,1,L"Planer öffnen");AppendMenuW(menu,0,2,L"Beenden");
   SetForegroundWindow(w);int cmd=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_RIGHTBUTTON,p.x,p.y,0,w,NULL);DestroyMenu(menu);
   if(cmd)SetEvent(cmd==1?show:stop);
  }return 0;
 }
 if(m==WM_TIMER){
  if(WaitForSingleObject(pi.hProcess,0)==WAIT_OBJECT_0){
   DWORD code;GetExitCodeProcess(pi.hProcess,&code);
   if(code)MessageBoxW(w,L"Startfehler. Bitte Diagnose.cmd im entpackten Ordner ausführen.",L"Fleet Planner",MB_OK);
   DestroyWindow(w);
  }else if(WaitForSingleObject(alert,0)==WAIT_OBJECT_0){
   ni.uFlags=NIF_INFO;wcscpy(ni.szInfoTitle,L"CCU Fleet Planner");
   wcscpy(ni.szInfo,L"Deine Flotte ist jetzt günstiger planbar. Angebote im RSI-Shop prüfen.");ni.dwInfoFlags=NIIF_INFO;
   Shell_NotifyIconW(NIM_MODIFY,&ni);
  }return 0;
 }
 if(m==WM_DESTROY){Shell_NotifyIconW(NIM_DELETE,&ni);PostQuitMessage(0);return 0;}
 return DefWindowProcW(w,m,a,b);
}
int WINAPI WinMain(HINSTANCE h,HINSTANCE prev,LPSTR args,int n){
 // Native messages must bypass the tray singleton. Forward only fixed arguments.
 int count=0;
 LPWSTR *argv=CommandLineToArgvW(GetCommandLineW(),&count);
 BOOL native=argv && ((count>=2 && !wcscmp(argv[1],L"chrome-extension://ebjmjojlbddhmjfidgbkepdkfdkjglka/")) ||
                      (count>=3 && !wcscmp(argv[2],L"fleet@clin.local")));
 if(argv) LocalFree(argv);
 if(native){
   WCHAR root[32768],exe[32768];
   DWORD size=GetModuleFileNameW(NULL,root,32768);
   if(!size || size>32720 || !wcsrchr(root,L'\\')) return 1;
   *wcsrchr(root,L'\\')=0;
   swprintf_s(exe,32768,L"%ls\\runtime\\python.exe",root);
   WCHAR command[]=L"python.exe -B -X utf8 connector.py native";
   STARTUPINFOW st={0};st.cb=sizeof st;st.dwFlags=STARTF_USESTDHANDLES;
   st.hStdInput=GetStdHandle(STD_INPUT_HANDLE);st.hStdOutput=GetStdHandle(STD_OUTPUT_HANDLE);
   st.hStdError=GetStdHandle(STD_ERROR_HANDLE);
   if(!SetHandleInformation(st.hStdInput,HANDLE_FLAG_INHERIT,HANDLE_FLAG_INHERIT) ||
      !SetHandleInformation(st.hStdOutput,HANDLE_FLAG_INHERIT,HANDLE_FLAG_INHERIT)) return 1;
   if(!CreateProcessW(exe,command,NULL,NULL,TRUE,CREATE_NO_WINDOW,NULL,root,&st,&pi))return 1;
   CloseHandle(pi.hThread);
   WaitForSingleObject(pi.hProcess,INFINITE);
   DWORD exitCode=1; GetExitCodeProcess(pi.hProcess,&exitCode);CloseHandle(pi.hProcess);
   return (int)exitCode;
 }
 show=CreateEventW(NULL,FALSE,FALSE,L"Local\\CCU02Open");
 if(GetLastError()==ERROR_ALREADY_EXISTS){SetEvent(show);return 0;}
 stop=CreateEventW(NULL,FALSE,FALSE,L"Local\\CCU02Exit");alert=CreateEventW(NULL,FALSE,FALSE,L"Local\\CCU02Alert");
 WCHAR dir[32768];GetModuleFileNameW(NULL,dir,32768);*wcsrchr(dir,L'\\')=0;SetCurrentDirectoryW(dir);
 STARTUPINFOW si={0};si.cb=sizeof si;
 WCHAR cmd[]=L"runtime\\pythonw.exe planner.py --tray";
 if(!CreateProcessW(L"runtime\\pythonw.exe",cmd,NULL,NULL,FALSE,0,NULL,dir,&si,&pi)){
 MessageBoxW(NULL,L"ZIP vollständig entpacken. runtime fehlt.",L"CCU Fleet Planner",MB_OK);return 1;}
 // The tray process must not retain the installation as its working directory.
 WCHAR profile[32768];
 DWORD plen=GetEnvironmentVariableW(L"USERPROFILE",profile,32768);
 if(plen && plen<32768) SetCurrentDirectoryW(profile);
 CloseHandle(pi.hThread);
 WNDCLASSW c={0}; c.lpfnWndProc=proc;c.hInstance=h;c.lpszClassName=L"CCU02";RegisterClassW(&c);
 HWND w=CreateWindowW(c.lpszClassName,L"Fleet",0,0,0,0,0,NULL,NULL,h,NULL);
 tip(w);SetTimer(w,1,650,NULL);MSG msg;while(GetMessageW(&msg,NULL,0,0)>0)DispatchMessageW(&msg);return 0;
}
