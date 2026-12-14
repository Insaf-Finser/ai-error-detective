def greet(name: str) -> str:
    return f"Hello, {name}"

def calculate_sum(number:int) ->str :
    sum=0
    for i in range(1,number+1):
        sum +=i
    return f"The Sum of {number} numbers : {sum}"

def execute(tool,arg):
    return tool["function"](*arg)

tools = {
    "greet": {
        "name": "greet",
        "function": greet,
        "description": "Greet the user",
        "arguments": {
            "name": str
        }
    },
    "sum":{
        "name": "sum",
        "function": calculate_sum,
        "description": "Calculates a sum",
        "arguments": {
            "number": int
        }
    }
}
def main():

    while True:
        valid = True
        print("\n\nWhich tools to u need :")
        result = ""
        for i,tool in enumerate(tools):
            print(f"{i} - {tool}")
        print(f"type exit to exit")
        tool = input("Enter tool name : ")

        if tool == "exit":
            break

        if tool in tools:
            # Execute the selected function
            args = tools[tool]["arguments"]
            argument=[]
            for arg,type in args.items():
                val= input(f"Enter {arg} : ")
                try:
                    converstion = type(val)
                    argument.append(converstion)
                    
                            
                except ValueError as e:
                    print(f" The Input is on wrong type.\n Expected type : {type} \n Error : {e}")
                    valid = False
                    break
            if valid:
                result = execute(tools[tool],argument)
                                                
                print(result)
                

                
            
        else:
            print("Tool not found")
        
        


if __name__ =="__main__":
    main()