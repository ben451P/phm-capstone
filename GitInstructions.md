# Salt-LightRelationshipTracking

routers - API endpoint folder 

schemas - Input/output data contracts 

services - python processing logic 

integrations - external API connections 



## Getting Started

### Important Git Commands

An important part of working with any big project is version control. Version control allows for developers to revert their changes in case new changes were to break the application (which happens a lot actually).

Github functions as a place where developers can store both their code and the revision history of their code. If their laptops get damaged or otherwise lose access to the local copy of their code, develpers can simply "pull down" a copy of their code from github and continue as if nothing has happened. 

While git functions as a tool on the local machine of the developer, Github functions as a service hosted on an online server. The tool git may also be run on the servers of Github computers.

```git clone```: Creates a copy of the online repository on the developer's computer and links them

```git add```: Stages the changes. In layman's terms, telling git to "look at" the specified files and start tracking them. The command is usually used as ```git add .```, with the ```.``` spcifying the current working directory.

```git commit -m "<message>"```: Commits the changes into the changelog. The ```-m``` allows you to specify a message that would go in double quotes.

```git push```: Pushes the local changelog and current files onto the online Github servers. Local changes should now sync up with the online changes

```git pull```: Pulls down the code on github into your current folder. This is used when you want to get the code on Github without creating a new copy of the code (aka when you have already been working on the code and have a local copy)

```git log --oneline```: Allows for you to view the changes that have been commited and the corresponding commit hash and commit message. Used to see changes over time.


If you have any questions with the following material, there should be stuff online, or if that material is too much (documentation sucks sometimes), please reach out to Ben.