; Instalador (Inno Setup, gratuito: https://jrsoftware.org/isinfo.php). Compile pelo construir.bat.
#define Nome "Topos de Bolo"
#define Versao "1.0"

[Setup]
AppId={{7B1C2D3E-4F50-4A61-8B72-93A4B5C6D7E8}
AppName={#Nome}
AppVersion={#Versao}
; instala na pasta do usuário: não pede senha de administrador e a pasta de temas pode ser alterada à vontade
DefaultDirName={localappdata}\TopoDeBolo
DisableDirPage=yes
DefaultGroupName={#Nome}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\saida_instalador
OutputBaseFilename=TopoDeBolo-Instalador
SetupIconFile=icone.ico
UninstallDisplayIcon={app}\TopoDeBolo.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
ShowLanguageDialog=no

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "atalho"; Description: "Criar um atalho na área de trabalho"; GroupDescription: "Atalhos:"

[Files]
; o programa (apagado e substituído a cada atualização)
Source: "..\dist\TopoDeBolo\*"; DestDir: "{app}"; Excludes: "temas\*,fontes\*,fontes_sugeridas\*,config.json,autoteste.txt,registro_de_erros.txt"; Flags: recursesubdirs ignoreversion
; temas, fontes e configuração: só são copiados se ainda não existirem, e NUNCA são apagados ao desinstalar,
; para não perder o que os usuários adicionaram
Source: "..\dist\TopoDeBolo\temas\*"; DestDir: "{app}\temas"; Flags: recursesubdirs onlyifdoesntexist uninsneveruninstall skipifsourcedoesntexist
Source: "..\dist\TopoDeBolo\fontes\*"; DestDir: "{app}\fontes"; Flags: recursesubdirs onlyifdoesntexist uninsneveruninstall skipifsourcedoesntexist
Source: "..\dist\TopoDeBolo\config.json"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall skipifsourcedoesntexist
Source: "..\dist\TopoDeBolo\fontes_sugeridas\*"; DestDir: "{app}\fontes_sugeridas"; Flags: recursesubdirs onlyifdoesntexist skipifsourcedoesntexist

[Dirs]
Name: "{app}\temas"; Flags: uninsneveruninstall
Name: "{app}\fontes"; Flags: uninsneveruninstall

[Icons]
Name: "{autoprograms}\{#Nome}"; Filename: "{app}\TopoDeBolo.exe"
Name: "{autoprograms}\{#Nome} - pasta dos temas"; Filename: "{app}\temas"
Name: "{autoprograms}\{#Nome} - pasta das fontes"; Filename: "{app}\fontes"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\TopoDeBolo.exe"; Tasks: atalho

[Run]
Filename: "{app}\TopoDeBolo.exe"; Description: "Abrir o {#Nome} agora"; Flags: nowait postinstall skipifsilent
